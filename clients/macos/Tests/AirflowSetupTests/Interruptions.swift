@testable import AirflowSetup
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
}
