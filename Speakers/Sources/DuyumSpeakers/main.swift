import Foundation
import CoreML
import FluidAudio
import Darwin

// Only anonymous pipes carry audio. A session has one process, one model and four slots.
private enum StreamError: Error { case invalidFrame, missingModel }
private let input = FileHandle.standardInput
private let output = FileHandle(fileDescriptor: dup(STDOUT_FILENO), closeOnDealloc: true)

private func readExactly(_ n: Int) throws -> Data? {
    var data = Data()
    while data.count < n {
        guard let block = try input.read(upToCount: n-data.count), !block.isEmpty else {
            if data.isEmpty { return nil }
            throw StreamError.invalidFrame
        }
        data.append(block)
    }
    return data
}

// Little-endian frame count followed by four Float32 probabilities per 80 ms.
private func send(_ values: ArraySlice<Float>) throws {
    var count = UInt32(values.count / 4).littleEndian
    var packet = withUnsafeBytes(of: &count) { Data($0) }
    values.withUnsafeBytes { packet.append(contentsOf: $0) }
    try output.write(contentsOf: packet)
}

private func run() throws {
    guard CommandLine.arguments.count == 2 else { throw StreamError.missingModel }
    let url = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
    let options = MLModelConfiguration()
    options.computeUnits = .cpuAndNeuralEngine
    let model = try MLModel(contentsOf: url, configuration: options)
    let config = SortformerConfig.fastV2_1
    var timeline = DiarizerTimelineConfig.sortformerDefault
    timeline.maxStoredFrames = 128
    timeline.storeSegments = false
    let diarizer = SortformerDiarizer(config: config, timelineConfig: timeline)
    diarizer.initialize(models: try SortformerModels(config: config, main: model))
    defer { diarizer.cleanup() }
    try send([])
    while true {
        // Drain temporary Foundation objects from both the header and payload reads.
        let finished = try autoreleasepool { () throws -> Bool in
            guard let header = try readExactly(4) else { return true }
            let count = Int(header.withUnsafeBytes { $0.loadUnaligned(as: UInt32.self) }.littleEndian)
            guard count <= 16000 else { throw StreamError.invalidFrame }
            let previous = diarizer.numFramesProcessed
            if count == 0 {
                _ = try diarizer.finalizeSession()
            } else {
                guard let bytes = try readExactly(count * 4) else { throw StreamError.invalidFrame }
                var samples = [Float](repeating: 0, count: count)
                _ = samples.withUnsafeMutableBytes { bytes.copyBytes(to: $0) }
                _ = try diarizer.process(samples: samples)
            }
            let added = diarizer.numFramesProcessed - previous
            let recent = diarizer.timeline.finalizedPredictions.suffix(added * 4)
            guard recent.count == added * 4 else { throw StreamError.invalidFrame }
            try send(recent)
            return count == 0
        }
        if finished { break }
    }
}

// Keep any library diagnostics off the binary channel.
_ = output.fileDescriptor
dup2(STDERR_FILENO, STDOUT_FILENO)
do {
    try run()
} catch {
    FileHandle.standardError.write(Data("Sortformer could not process this stream.\n".utf8))
    exit(1)
}
