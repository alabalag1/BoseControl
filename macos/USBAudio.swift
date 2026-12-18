import CoreAudio
import IOKit
import SwiftUI

// USB enumeration is independent of the Bluetooth helper, including when
// the helper is blocked waiting for a connection.
struct BoseUSB: Equatable {
    let name: String
    var output: AudioDeviceID?
    var volume: Float?
    var muted: Bool?

    private static func property(_ selector: AudioObjectPropertySelector,
                                 output: Bool = false) -> AudioObjectPropertyAddress {
        .init(mSelector: selector,
              mScope: output ? kAudioObjectPropertyScopeOutput : kAudioObjectPropertyScopeGlobal,
              mElement: kAudioObjectPropertyElementMain)
    }

    private static func read(_ id: AudioDeviceID, _ selector: AudioObjectPropertySelector,
                             output: Bool = false) -> UInt32? {
        var address = property(selector, output: output)
        var size: UInt32 = 4
        var value: UInt32 = 0
        if output {
            var writable: DarwinBoolean = false
            guard AudioObjectIsPropertySettable(id, &address, &writable) == noErr,
                  writable.boolValue else { return nil }
        }
        guard AudioObjectGetPropertyData(id, &address, 0, nil, &size, &value) == noErr,
              size == 4 else { return nil }
        return value
    }

    private static func outputs() -> [BoseUSB] {
        let system = AudioObjectID(kAudioObjectSystemObject)
        var address = property(kAudioHardwarePropertyDevices)
        var bytes: UInt32 = 0
        guard AudioObjectGetPropertyDataSize(system, &address, 0, nil, &bytes) == noErr,
              bytes > 0 else { return [] }
        var ids = [AudioDeviceID](repeating: 0, count: Int(bytes) / 4)
        guard AudioObjectGetPropertyData(system, &address, 0, nil, &bytes, &ids) == noErr else { return [] }
        return ids.compactMap { id in
            guard read(id, kAudioDevicePropertyTransportType) == kAudioDeviceTransportTypeUSB
                else { return nil }
            var key = property(kAudioObjectPropertyName)
            var name: Unmanaged<CFString>?
            var length = UInt32(MemoryLayout.size(ofValue: name))
            guard AudioObjectGetPropertyData(id, &key, 0, nil, &length, &name) == noErr,
                  let label = name?.takeRetainedValue() as String? else { return nil }
            let volume = read(id, kAudioDevicePropertyVolumeScalar, output: true)
            let mute = read(id, kAudioDevicePropertyMute, output: true)
            guard volume != nil || mute != nil else { return nil }
            return BoseUSB(name: label, output: id, volume: volume.map(Float.init(bitPattern:)),
                           muted: mute.map { $0 != 0 })
        }
    }

    static func scan() -> [BoseUSB] {
        var iterator: io_iterator_t = 0
        guard IOServiceGetMatchingServices(kIOMainPortDefault, IOServiceMatching("IOUSBHostDevice"),
                                           &iterator) == KERN_SUCCESS else { return [] }
        defer { IOObjectRelease(iterator) }
        var names: [String] = []
        while true {
            let item = IOIteratorNext(iterator)
            guard item != 0 else { break }
            defer { IOObjectRelease(item) }
            func field(_ key: String) -> Any? {
                IORegistryEntryCreateCFProperty(item, key as CFString, nil, 0)?.takeRetainedValue()
            }
            guard field("idVendor") as? Int == 0x05a7 else { continue }
            names.append(field("USB Product Name") as? String ?? "Bose USB device")
        }
        guard !names.isEmpty else { return [] }
        let audio = outputs()
        return names.sorted().map { name in
            let matches = audio.filter { $0.name == name }
            // Avoid guessing which physical device to change for duplicate names.
            if matches.count == 1 && names.filter({ $0 == name }).count == 1 { return matches[0] }
            return BoseUSB(name: name)
        }
    }

    func set(_ selector: AudioObjectPropertySelector, bits: UInt32) -> Bool {
        guard let output, Self.scan().contains(where: { $0.output == output && $0.name == name })
            else { return false }
        var address = Self.property(selector, output: true)
        var value = bits
        return AudioObjectSetPropertyData(output, &address, 0, nil, 4, &value) == noErr
    }
}

struct USBPanel: View {
    @ViewState private var devices: [BoseUSB] = []
    @ViewState private var draft: Float?
    @ViewState private var failed = false

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            ForEach(Array(devices.enumerated()), id: \.offset) { _, device in
                Label(device.name, systemImage: "cable.connector").font(.headline)
                if let level = device.volume, devices.count == 1 {
                    HStack {
                        Text("USB volume")
                        Slider(value: Binding(get: { draft ?? level }, set: { draft = $0 }),
                               in: 0...1, onEditingChanged: { editing in
                            if !editing, let value = draft {
                                failed = !device.set(kAudioDevicePropertyVolumeScalar, bits: value.bitPattern)
                                draft = nil
                                devices = BoseUSB.scan()
                            }
                        })
                        Text("\(Int((draft ?? level) * 100))%").monospacedDigit()
                        if let muted = device.muted {
                            Button(muted ? "Unmute" : "Mute") {
                                failed = !device.set(kAudioDevicePropertyMute, bits: muted ? 0 : 1)
                                devices = BoseUSB.scan()
                            }
                        }
                    }
                }
            }
            if !devices.isEmpty {
                Text("USB detected. Headphone settings use Bluetooth.").foregroundStyle(.secondary)
                if failed { Text("Couldn’t change the USB output.").foregroundStyle(.orange) }
            }
        }
        .task {
            while !Task.isCancelled {
                let found = BoseUSB.scan()
                if found.map(\.output) != devices.map(\.output) { draft = nil; failed = false }
                if found != devices { devices = found }
                try? await Task.sleep(for: .seconds(2))
            }
        }
    }
}
