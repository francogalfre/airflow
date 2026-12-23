import Foundation

protocol SetupSource: Sendable {
    func manifest() async throws -> Manifest
    func fetch(_ item: Manifest.Item, to destination: URL, progress: @Sendable (Phase) async -> Void) async throws
    func unpackedSizes() async throws -> [String: Int64]?
}

extension SetupSource {
    func unpackedSizes() async throws -> [String: Int64]? { nil }
}

extension Fetcher: SetupSource {}
