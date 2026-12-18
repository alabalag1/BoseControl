import Foundation
import Darwin
import SwiftUI

struct ListeningMode: Codable, Identifiable {
    let id: Int
    let name: String
    let command: String

    var icon: String {
        switch command {
        case "quiet": "waveform.slash"
        case "aware": "ear"
        case "immersion": "waveform"
        case "cinema": "film"
        default: "slider.horizontal.3"
        }
    }
}

struct AudioSettings: Codable {
    var cncLevel: Int
    var spatial: Int
    var windBlock: Bool
    var ancToggle: Bool

    enum CodingKeys: String, CodingKey {
        case cncLevel = "cnc_level", spatial, windBlock = "wind_block", ancToggle = "anc_toggle"
    }
}

/// Direct noise cancellation on models without [31.10] audio settings
/// (QC45, QuietComfort Headphones, QC Earbuds, NC 700). 0 is maximum ANC.
struct CNCLevel: Codable {
    var level: Int
    var maximum: Int
}

struct EQBand: Codable, Identifiable {
    let id: Int
    let name: String
    let minimum: Int
    let maximum: Int
    var value: Int
}

struct Headphones: Codable {
    let model: String
    var name: String?
    var firmware: String?
    var battery: Int?
    var profiles: [ListeningMode]?
    var mode: Int?
    var audio: AudioSettings?
    var cnc: CNCLevel?
    var anr: String?
    var eq: [EQBand]?
    var sidetone: String?
    var multipoint: Bool?
    var autoPause: Bool?
    var autoAnswer: Bool?
    var prompts: Bool?
    var unavailable: [String]
    /// Controls pybmap reads but does not write until verified on hardware.
    var readOnly: [String]?

    func isReadOnly(_ control: String) -> Bool { readOnly?.contains(control) == true }

    var title: String { name.flatMap { $0.isEmpty ? nil : $0 } ?? model }
    var activeMode: String? { profiles?.first { $0.id == mode }?.name ?? anr?.capitalized }

    static let demo = Headphones(
        model: "Bose QuietComfort Ultra (2nd Gen)", name: "QuietComfort Ultra",
        firmware: "8.2.20", battery: 78,
        profiles: [
            .init(id: 0, name: "Quiet", command: "quiet"),
            .init(id: 1, name: "Aware", command: "aware"),
            .init(id: 2, name: "Immersion", command: "immersion"),
            .init(id: 3, name: "Cinema", command: "cinema"),
        ], mode: 0, audio: .init(cncLevel: 2, spatial: 0, windBlock: false, ancToggle: true),
        eq: [
            .init(id: 0, name: "Bass", minimum: -10, maximum: 10, value: 3),
            .init(id: 1, name: "Mid", minimum: -10, maximum: 10, value: 0),
            .init(id: 2, name: "Treble", minimum: -10, maximum: 10, value: 2),
        ], sidetone: "low", multipoint: true, autoPause: true, autoAnswer: false,
        prompts: true, unavailable: []
    )
}

enum SettingValue: Encodable, Sendable {
    case number(Int), text(String), toggle(Bool), bands([Int])

    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        switch self {
        case .number(let value): try container.encode(value)
        case .text(let value): try container.encode(value)
        case .toggle(let value): try container.encode(value)
        case .bands(let values): try container.encode(values)
        }
    }
}

struct BridgeRequest: Encodable, Sendable {
    var address: String?
    var deviceType: String?
    var control: String?
    var value: SettingValue?
    var previous: Headphones?
}

struct BridgeReply: Decodable, Sendable {
    var snapshot: Headphones?
    var address: String?
    var deviceType: String?
    var warning: String?
    var error: String?
}

private struct BridgeError: LocalizedError {
    let message: String
    var errorDescription: String? { message }
}

// Serializes requests off the main actor and retains the helper/RFCOMM session.
actor BridgeClient {
    private var process: Process?
    private var input: FileHandle?
    private var output: FileHandle?
    private let timeoutSeconds: Double

    init(timeoutSeconds: Double = 60) {
        self.timeoutSeconds = timeoutSeconds
    }

    private func start() throws {
        if process?.isRunning == true { return }
        stop()
        let bundle = Bundle.main
        // An absolute path names a local development Python; a relative one
        // names the runtime bundled in Contents/Resources (standalone build).
        guard let configured = bundle.object(forInfoDictionaryKey: "BoseControlPython") as? String,
              let python = configured.hasPrefix("/") ? configured
                  : bundle.resourceURL?.appendingPathComponent(configured).path,
              FileManager.default.isExecutableFile(atPath: python),
              let script = bundle.url(forResource: "bridge", withExtension: "py") else {
            throw BridgeError(message: "The Python environment is missing. Rebuild Bose Control from the repository.")
        }
        let child = Process()
        let stdin = Pipe()
        let stdout = Pipe()
        child.executableURL = URL(fileURLWithPath: python)
        child.arguments = ["-B", "-E", "-s", script.path, "--server"]
        child.standardInput = stdin
        child.standardOutput = stdout
        child.standardError = FileHandle.nullDevice
        // A helper can die between isRunning and write; report EPIPE instead
        // of letting SIGPIPE terminate the app.
        _ = fcntl(stdin.fileHandleForWriting.fileDescriptor, F_SETNOSIGPIPE, 1)
        try child.run()
        process = child
        input = stdin.fileHandleForWriting
        output = stdout.fileHandleForReading
        // Keep only the parent's pipe ends, so helper exit produces EOF.
        try? stdin.fileHandleForReading.close()
        try? stdout.fileHandleForWriting.close()
    }

    func stop() {
        try? input?.close()
        try? output?.close()
        if let process, process.isRunning {
            kill(process.processIdentifier, SIGKILL)
            process.waitUntilExit()
        }
        input = nil
        output = nil
        process = nil
    }

    func run(_ request: BridgeRequest) throws -> BridgeReply {
        try start()
        guard let child = process, let input, let output else {
            throw BridgeError(message: "The Bluetooth helper could not start.")
        }
        // SIGKILL also releases a helper stuck inside an OS Bluetooth call.
        let timeout = DispatchWorkItem {
            if child.isRunning { kill(child.processIdentifier, SIGKILL) }
        }
        DispatchQueue.global().asyncAfter(deadline: .now() + timeoutSeconds, execute: timeout)
        defer { timeout.cancel() }
        do {
            var requestData = try JSONEncoder().encode(request)
            requestData.append(0x0A)
            try input.write(contentsOf: requestData)
            var data = Data()
            while let byte = try output.read(upToCount: 1), !byte.isEmpty {
                if byte[0] == 0x0A {
                    return try JSONDecoder().decode(BridgeReply.self, from: data)
                }
                data.append(byte)
                guard data.count <= 1_048_576 else {
                    throw BridgeError(message: "The Bluetooth helper returned an oversized response.")
                }
            }
            throw BridgeError(message: "The Bluetooth helper stopped or timed out. Use Refresh to reconnect; check Bluetooth permission if this continues.")
        } catch {
            stop()
            throw error
        }
    }
}

@MainActor
final class HeadphoneStore: ObservableObject {
    @Published private(set) var headphones: Headphones?
    @Published private(set) var isBusy = false
    @Published private(set) var message: String?
    let demo: Bool

    private let bridge = BridgeClient()
    private var address: String?
    private var deviceType: String?

    init(demo: Bool) {
        self.demo = demo
        headphones = demo ? .demo : nil
    }

    func refresh() {
        perform(.init(address: address, deviceType: deviceType))
    }

    func update(_ control: String, _ value: SettingValue) {
        guard let headphones, !isBusy else { return }
        if demo {
            updateDemo(control, value)
        } else {
            perform(.init(address: address, deviceType: deviceType, control: control,
                          value: value, previous: headphones))
        }
    }

    private func perform(_ request: BridgeRequest) {
        guard !demo, !isBusy else { return }
        isBusy = true
        message = nil
        Task {
            defer { isBusy = false }
            do {
                let reply = try await bridge.run(request)
                guard let snapshot = reply.snapshot else {
                    throw BridgeError(message: reply.error ?? "The headphones returned no status.")
                }
                headphones = snapshot
                address = reply.address
                deviceType = reply.deviceType
                message = reply.warning
            } catch {
                headphones = nil
                address = nil
                deviceType = nil
                message = error.localizedDescription
            }
        }
    }

    private func updateDemo(_ control: String, _ value: SettingValue) {
        guard var device = headphones else { return }
        switch (control, value) {
        case ("mode", .text(let value)): device.mode = device.profiles?.first { $0.command == value }?.id
        case ("anr", .text(let value)): device.anr = value
        case ("noise", .number(let value)): device.audio?.cncLevel = value
        case ("spatial", .text(let value)): device.audio?.spatial = ["off", "room", "head"].firstIndex(of: value) ?? 0
        case ("wind", .toggle(let value)): device.audio?.windBlock = value
        case ("anc", .toggle(let value)): device.audio?.ancToggle = value
        case ("eq", .bands(let values)):
            device.eq = device.eq?.map { band in
                var band = band
                band.value = values[band.id]
                return band
            }
        case ("sidetone", .text(let value)): device.sidetone = value
        case ("multipoint", .toggle(let value)): device.multipoint = value
        case ("autoPause", .toggle(let value)): device.autoPause = value
        case ("autoAnswer", .toggle(let value)): device.autoAnswer = value
        case ("prompts", .toggle(let value)): device.prompts = value
        default: return
        }
        headphones = device
    }
}
