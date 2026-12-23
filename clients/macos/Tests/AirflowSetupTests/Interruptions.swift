@testable import AirflowSetup
import Darwin
import Foundation
import Testing

extension Downloads {
    @Test func aConnectionThatKeepsDroppingStillFinishes() async throws {
        defer { try? FileManager.default.removeItem(at: root) }
        let release = try JSONDecoder().decode(Manifest.self, from: manifest(entry("models/test", body: body)))
        var pieces = [Response(body: body.prefix(1))]
        for offset in 1..<body.count {
            pieces.append(Response(status: 206, headers: ["Content-Range": "bytes \(offset)-5/6"],
                                   body: body.dropFirst(offset).prefix(1)))
        }
        let configuration = Stub.serve(pieces)

        try await Fetcher(folder: folder, configuration: configuration, delay: .zero)
            .fetch(release.items[0], to: destination) { _ in }

        #expect(try Data(contentsOf: destination) == body)
        #expect(Stub.requests.count == body.count)
    }

    @Test func aLostConnectionIsTakenUpAgainWithoutThePerson() async throws {
        defer { try? FileManager.default.removeItem(at: root) }
        let release = manifest(entry("models/main", body: body))
        let configuration = Stub.serve(Response(status: 0), Response(body: release), Response(body: body))
        let setup = Setup(source: .folder(folder), root: root, configuration: configuration)
        setup.recovery = Recovery(first: .milliseconds(1))

        await setup.start()?.value
        await wait { setup.allDone }

        #expect(setup.allDone && setup.failure == nil)
    }

    @Test func aFailureThatDoesNotPassWaitsForThePerson() async throws {
        defer { try? FileManager.default.removeItem(at: root) }
        let setup = Setup(source: .folder(folder), root: root, configuration: Stub.serve(Response(status: 404)))
        setup.recovery = Recovery(first: .milliseconds(1))

        await setup.start()?.value
        try await Task.sleep(for: .milliseconds(100))

        #expect(setup.failure == .http(404) && Stub.requests.count == 1)
    }

    @Test func aPayloadReceivedWholeIsNotDownloadedAgain() async throws {
        defer { try? FileManager.default.removeItem(at: root) }
        let release = manifest(entry("models/main", body: body))
        let items = try JSONDecoder().decode(Manifest.self, from: release).items
        try body.write(to: Installer(root: root).cache(items[0]))
        let setup = Setup(source: .folder(folder), root: root, configuration: Stub.serve(Response(body: release)))

        await setup.start()?.value

        #expect(setup.allDone && Stub.requests.count == 1)
        #expect(try Data(contentsOf: root.appending(path: "models/main")) == body)
    }

    @Test func aSecondCopyWaitsForTheFirstToFinish() async throws {
        defer { try? FileManager.default.removeItem(at: root) }
        let first = open(root.path, O_RDONLY | O_DIRECTORY)
        #expect(flock(first, LOCK_EX | LOCK_NB) == 0)
        let release = manifest(entry("models/main", body: body))
        let setup = Setup(source: .folder(folder), root: root,
                          configuration: Stub.serve(Response(body: release), Response(body: body)))
        setup.lockPause = .milliseconds(1)

        let run = setup.start()
        try await Task.sleep(for: .milliseconds(100))
        #expect(Stub.requests.isEmpty && !setup.requiredDone)

        close(first)
        await run?.value
        #expect(setup.allDone)
    }

    @Test func theSpaceToUnpackIsAskedForBeforeDownloading() async throws {
        defer { try? FileManager.default.removeItem(at: root) }
        let plain = entry("models/main", body: body)
        let release = manifest(plain.replacingOccurrences(of: "\"required\"", with: "\"unpacked_bytes\":10,\"required\""))
        let setup = Setup(source: .folder(folder), root: root, configuration: Stub.serve(Response(body: release)))
        setup.capacity = { _ in 15 }

        await setup.start()?.value

        #expect(setup.failure == .space(1) && Stub.requests.count == 1)
    }

    private func wait(until isDone: () -> Bool) async {
        for _ in 0..<500 where !isDone() { try? await Task.sleep(for: .milliseconds(10)) }
    }
}

@Test func theWaitGrowsUntilAMinuteAndStartsAgain() {
    var recovery = Recovery(first: .seconds(5))

    #expect((0..<6).map { _ in recovery.wait() } == [5, 10, 20, 40, 60, 60].map { .seconds($0) })

    recovery.reset()
    #expect(recovery.wait() == .seconds(5))
}
