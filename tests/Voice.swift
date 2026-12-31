import Foundation
import AVFoundation

// Test fixture: synthesize voices to a pipe, without playing or saving them.
let synth = AVSpeechSynthesizer()
let phrase = AVSpeechUtterance(string: CommandLine.arguments[2])
guard let voice = AVSpeechSynthesisVoice.speechVoices().first(where: { $0.name == CommandLine.arguments[1] }) else { exit(2) }
phrase.voice = voice
let format = AVAudioFormat(standardFormatWithSampleRate: 16000, channels: 1)!
var converter: AVAudioConverter?
synth.write(phrase) { buffer in
    guard let pcm = buffer as? AVAudioPCMBuffer, pcm.frameLength > 0 else { exit(0) }
    if converter == nil { converter = AVAudioConverter(from: pcm.format, to: format) }
    let res = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: pcm.frameLength * 3)!
    var sent = false
    var error: NSError?
    let status = converter!.convert(to: res, error: &error) { _, state in
        if sent { state.pointee = .noDataNow; return nil }
        sent = true; state.pointee = .haveData; return pcm
    }
    if status == .error { exit(3) }
    FileHandle.standardOutput.write(Data(bytes: res.floatChannelData![0], count: Int(res.frameLength)*4))
}
RunLoop.main.run()
