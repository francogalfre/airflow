import Foundation

/// How long to wait before a run that lost its connection goes on by itself.
struct Recovery {
    private static let longest: Duration = .seconds(60)
    private let first: Duration
    private var next: Duration

    init(first: Duration = .seconds(5)) {
        self.first = first
        next = first
    }

    /// The wait before the next try, twice as long each time in a row.
    mutating func wait() -> Duration {
        defer { next = min(next * 2, Self.longest) }
        return next
    }

    mutating func reset() {
        next = first
    }
}

extension SetupIssue {
    init(_ error: Error) {
        switch error {
        case let issue as SetupIssue: self = issue
        case let error as URLError: self = error.code == .notConnectedToInternet ? .offline : .network
        case is DecodingError: self = .manifest
        default: self = .storage
        }
    }

    /// Whether the failure can end without the person doing anything about it.
    var isPassing: Bool {
        switch self {
        case .offline, .network: true
        case .http(let code): code >= 500 || code == 429
        default: false
        }
    }
}
