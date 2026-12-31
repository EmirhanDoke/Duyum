import AVFoundation
import Foundation

// File stream: one little-endian Float64 duration, then 16 kHz mono Float32 PCM.
// The caller reads incrementally. Pipe backpressure bounds memory on long files.
enum FileAudio {
    private static let unsupported = "Dosya açılamadı. Ses biçimi bu Mac’te desteklenmiyor veya dosya bozuk."
    private static let noAudio = "Dosyada okunabilir bir ses parçası bulunamadı."

    static func read(_ url: URL) async {
        let converter = Resampler(fileMode: true)
        do {
            switch url.pathExtension.lowercased() {
            case "mov", "mp4", "m4v", "webm", "mkv":
                try await readTrack(url, converter)
            default:
                try readAudio(url, converter)
            }
            while true {
                guard let tail = converter.finish() else { fail("Ses dönüşümü tamamlanamadı.") }
                if tail.isEmpty { break }
                try FileHandle.standardOutput.write(contentsOf: tail)
            }
        } catch {
            fail(unsupported)
        }
    }

    private static func header(_ duration: Double) throws {
        var seconds = (duration.isFinite && duration > 0 ? duration : 0).bitPattern.littleEndian
        try FileHandle.standardOutput.write(contentsOf: withUnsafeBytes(of: &seconds) { Data($0) })
    }

    private static func write(_ data: Data?) throws {
        guard let data else { fail("Ses 16 kHz mono biçimine dönüştürülemedi.") }
        if !data.isEmpty { try FileHandle.standardOutput.write(contentsOf: data) }
    }

    private static func readAudio(_ url: URL, _ converter: Resampler) throws {
        let file = try AVAudioFile(forReading: url)
        let format = file.processingFormat
        guard format.sampleRate > 0,
              let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 8192)
        else { fail(unsupported) }
        let frames = file.length
        try header(Double(frames) / format.sampleRate)
        var count: AVAudioFramePosition = 0
        while count < frames {
            try file.read(into: buffer, frameCount: buffer.frameCapacity)
            if buffer.frameLength == 0 { break }
            count += AVAudioFramePosition(buffer.frameLength)
            try autoreleasepool { try write(converter.convert(buffer)) }
            if buffer.frameLength < buffer.frameCapacity { break }
        }
    }

    private static func readTrack(_ url: URL, _ converter: Resampler) async throws {
        let asset = AVURLAsset(url: url, options: [
            AVURLAssetReferenceRestrictionsKey: AVAssetReferenceRestrictions.forbidAll.rawValue
        ])
        guard let track = try await asset.loadTracks(withMediaType: .audio).first else { fail(noAudio) }
        let duration = try await track.load(.timeRange).duration.seconds
        let reader = try AVAssetReader(asset: asset)
        let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
            AVFormatIDKey: kAudioFormatLinearPCM,
            AVLinearPCMIsFloatKey: true, AVLinearPCMBitDepthKey: 32,
            AVLinearPCMIsNonInterleaved: true
        ])
        output.alwaysCopiesSampleData = false
        guard reader.canAdd(output) else { fail(unsupported) }
        reader.add(output)
        guard reader.startReading() else { fail(unsupported) }
        try header(duration)
        while let sample = output.copyNextSampleBuffer() {
            if sample.numSamples > 0 {
                try autoreleasepool { try write(converter.convert(sample)) }
            }
        }
        guard reader.status == .completed else { fail(unsupported) }
    }
}
