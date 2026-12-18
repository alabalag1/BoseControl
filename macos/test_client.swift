import Foundation

@main
struct BridgeClientTests {
    static func main() async throws {
        let client = BridgeClient(timeoutSeconds: 1)
        let first = try await client.run(.init())
        let second = try await client.run(.init())
        precondition(first.snapshot?.battery == 1)
        precondition(second.snapshot?.battery == 2, "Helper must survive between requests")
        for control in ["crash", "hang", "malformed"] {
            do {
                _ = try await client.run(.init(control: control))
                fatalError("Expected helper failure: \(control)")
            } catch {}
            let recovered = try await client.run(.init())
            precondition(recovered.snapshot?.battery == 1, "Restart helper after failure")
        }
        await client.stop()
        print("Bridge client: reuse, EOF, timeout, malformed reply, and recovery passed")
    }
}
