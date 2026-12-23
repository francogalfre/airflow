import Foundation

@testable import Airflow

final class FakeFlags: FlagStore {
    private var values: [String: Any] = [:]

    func bool(forKey key: String) -> Bool { values[key] as? Bool ?? false }
    func set(_ isOn: Bool, forKey key: String) { values[key] = isOn }
    func data(forKey key: String) -> Data? { values[key] as? Data }
    func set(_ value: Any?, forKey key: String) { values[key] = value }
}
