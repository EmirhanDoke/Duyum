import Foundation
import ScreenCaptureKit
import AVFoundation

// Each packet has source, number of Float32 samples and wall-clock time in ms.
func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

final class Resampler {
    private var converter: AVAudioConverter?
    private let fileMode: Bool
    init(fileMode: Bool = false) { self.fileMode = fileMode }
    let output = AVAudioFormat(standardFormatWithSampleRate: 16000, channels: 1)!
    func convert(_ sb: CMSampleBuffer) -> Data? {
        guard let desc = sb.formatDescription else { return nil }
        let format = AVAudioFormat(cmAudioFormatDescription: desc)
        guard sb.numSamples > 0, format.sampleRate > 0,
              let pcm = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(sb.numSamples))
        else { return nil }
        pcm.frameLength = pcm.frameCapacity
        guard CMSampleBufferCopyPCMDataIntoAudioBufferList(sb, at: 0, frameCount: Int32(sb.numSamples),
            into: pcm.mutableAudioBufferList) == noErr else { return nil }
        return convert(pcm)
    }

    func convert(_ pcm: AVAudioPCMBuffer) -> Data? {
        let format = pcm.format
        if converter?.inputFormat != format {
            converter = AVAudioConverter(from: format, to: output)
            if fileMode {
                converter?.downmix = format.channelCount > 1
            } else {
                converter?.primeMethod = .none
            }
        }
        guard let conv = converter, let resampled = AVAudioPCMBuffer(pcmFormat: output,
               frameCapacity: AVAudioFrameCount(Double(pcm.frameLength) * output.sampleRate / format.sampleRate) + 64)
        else { return nil }
        return pull(conv, resampled, pcm)
    }

    // Drain the sample-rate converter after the last file buffer.
    func finish() -> Data? {
        guard let conv = converter else { return Data() }
        guard let buffer = AVAudioPCMBuffer(pcmFormat: output, frameCapacity: 4096) else { return nil }
        return pull(conv, buffer, nil)
    }

    private func pull(_ conv: AVAudioConverter, _ resampled: AVAudioPCMBuffer,
                      _ pcm: AVAudioPCMBuffer?) -> Data? {
        var sent = false
        var error: NSError?
        let status = conv.convert(to: resampled, error: &error) { _, state in
            guard let pcm else { state.pointee = .endOfStream; return nil }
            if sent { state.pointee = .noDataNow; return nil }
            sent = true; state.pointee = .haveData; return pcm
        }
        guard status != .error, let samples = resampled.floatChannelData?[0] else { return nil }
        return Data(bytes: samples, count: Int(resampled.frameLength) * 4)
    }
}

final class Sink: NSObject, SCStreamOutput, SCStreamDelegate, AVCaptureAudioDataOutputSampleBufferDelegate {
    private let system = Resampler(), microphone = Resampler()
    func stream(_ stream: SCStream, didStopWithError error: Error) {
        fail("Ses akışı kesildi. " + error.localizedDescription)
    }
    func stream(_ stream: SCStream, didOutputSampleBuffer sb: CMSampleBuffer, of type: SCStreamOutputType) {
        guard sb.isValid, sb.numSamples > 0, type == .audio || type == .microphone else { return }
        send(sb, mic: type == .microphone)
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput sb: CMSampleBuffer,
                       from connection: AVCaptureConnection) {
        guard sb.isValid, sb.numSamples > 0 else { return }
        send(sb, mic: true)
    }

    private func send(_ sb: CMSampleBuffer, mic: Bool) {
        guard let pcm = (mic ? microphone : system).convert(sb) else {
            fail(mic ? "Mikrofon sesi dönüştürülemedi. Mac’in ses girişini kontrol edin."
                     : "Ses biçimi dönüştürülemedi. Mac’in ses çıkışını kontrol edin.")
        }
        if pcm.isEmpty { return }
        let header: [UInt32] = [mic ? 1 : 0, UInt32(pcm.count / 4)]
        let now = UInt64(DispatchTime.now().uptimeNanoseconds / 1000000)
        var packet = header.withUnsafeBytes { Data($0) }
        withUnsafeBytes(of: now) { packet.append(contentsOf: $0) }
        packet.append(pcm)
        FileHandle.standardOutput.write(packet)
    }
}

@main struct Capture {
    // Avoid creating a ScreenCaptureKit stream or requesting screen access for mic-only sessions.
    private static func microphoneOnly() async {
        guard let device = AVCaptureDevice.default(for: .audio) else { fail("Mikrofon bulunamadı.") }
        let session = AVCaptureSession()
        let output = AVCaptureAudioDataOutput()
        let sink = Sink()
        let queue = DispatchQueue(label: "local.duyum.microphone")
        guard let input = try? AVCaptureDeviceInput(device: device), session.canAddInput(input) else {
            fail("Mikrofon açılamadı. Ses girişini kontrol edin.")
        }
        session.addInput(input)
        guard session.canAddOutput(output) else { fail("Mikrofon açılamadı. Ses girişini kontrol edin.") }
        output.setSampleBufferDelegate(sink, queue: queue)
        session.addOutput(output)
        let observer = NotificationCenter.default.addObserver(
            forName: AVCaptureSession.runtimeErrorNotification, object: session, queue: nil
        ) { _ in fail("Mikrofon bağlantısı kesildi.") }
        session.startRunning()
        guard session.isRunning else { fail("Mikrofon açılamadı. Ses girişini kontrol edin.") }
        queue.sync { FileHandle.standardOutput.write(Data(repeating: 0, count: 16)) }
        while true {
            try? await Task.sleep(nanoseconds: 10_000_000_000)
            withExtendedLifetime((sink, session, observer)) {}
        }
    }

    static func main() async {
        if CommandLine.arguments.dropFirst().first == "--file" {
            guard CommandLine.arguments.count == 3 else { fail("Dosya yolu eksik.") }
            await FileAudio.read(URL(fileURLWithPath: CommandLine.arguments[2]))
            return
        }
        let micOnly = CommandLine.arguments.contains("--mic-only")
        let mic = micOnly || CommandLine.arguments.contains("--mic")
        // A closed pipe means the desktop app exited, even while waiting for permission.
        DispatchQueue.global().async { _ = FileHandle.standardInput.readDataToEndOfFile(); exit(0) }
        if mic && AVCaptureDevice.authorizationStatus(for: .audio) != .authorized {
            guard await AVCaptureDevice.requestAccess(for: .audio) else {
                fail("Mikrofon erişimi kapalı. Sistem Ayarları → Gizlilik ve Güvenlik → Mikrofon bölümünden izin verin veya mikrofonu kapatın.")
            }
        }
        if micOnly {
            await microphoneOnly()
            return
        }
        do {
            let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
            guard let display = content.displays.first else { fail("Bağlı ekran bulunamadı.") }
            let filter = SCContentFilter(display: display, excludingWindows: [])
            let config = SCStreamConfiguration()
            config.capturesAudio = true
            config.excludesCurrentProcessAudio = true
            config.sampleRate = 48000
            config.channelCount = 2
            config.captureMicrophone = mic
            config.width = 2; config.height = 2
            config.minimumFrameInterval = CMTime(seconds: 1, preferredTimescale: 1)
            let sink = Sink()
            let queue = DispatchQueue(label: "local.duyum.audio")
            let stream = SCStream(filter: filter, configuration: config, delegate: sink)
            try stream.addStreamOutput(sink, type: .audio, sampleHandlerQueue: queue)
            if mic { try stream.addStreamOutput(sink, type: .microphone, sampleHandlerQueue: queue) }
            try await stream.startCapture()
            // Ready marker. No screen/video output is registered.
            queue.sync { FileHandle.standardOutput.write(Data(repeating: 0, count: 16)) }
            while true { try await Task.sleep(nanoseconds: 10_000_000_000); withExtendedLifetime((sink, stream)) {} }
        } catch let error as SCStreamError where error.code == .userDeclined {
            fail("Sistem sesi erişimi kapalı. Sistem Ayarları → Gizlilik ve Güvenlik → Ekran ve Sistem Sesi Kaydı bölümünde Duyum’a izin verip uygulamayı yeniden açın. İzin zaten açıksa eski kaydı kaldırıp Uygulamalar klasöründeki Duyum’u ekleyin.")
        } catch {
            fail("Sistem sesi alınamadı. " + error.localizedDescription)
        }
    }
}
