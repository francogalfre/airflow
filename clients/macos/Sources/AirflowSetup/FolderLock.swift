import Darwin
import Foundation

/// Lets one copy of Airflow at a time write in a folder; the system frees it when that copy ends.
struct FolderLock: Sendable {
    private let descriptor: Int32

    /// Wait until no other copy is installing in the folder.
    static func take(_ folder: URL, checkingEvery pause: Duration) async throws -> FolderLock {
        do {
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        } catch {
            throw SetupIssue.storage
        }

        let descriptor = open(folder.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard descriptor >= 0 else { throw SetupIssue.storage }

        let lock = FolderLock(descriptor: descriptor)
        do {
            while try lock.isHeldElsewhere() { try await Task.sleep(for: pause) }
        } catch {
            lock.release()
            throw error
        }

        return lock
    }

    func release() {
        _ = close(descriptor)
    }

    private func isHeldElsewhere() throws -> Bool {
        if flock(descriptor, LOCK_EX | LOCK_NB) == 0 { return false }

        switch errno {
        case EWOULDBLOCK, EINTR: return true
        case ENOTSUP: return false
        default: throw SetupIssue.storage
        }
    }
}
