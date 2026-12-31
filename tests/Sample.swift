// Turn an offline fixture into the same stereo PCM buffers supplied by ScreenCaptureKit.
import Foundation
import AVFoundation
@main struct Test {
    static func main() throws {
        let f = try AVAudioFile(forReading:URL(fileURLWithPath:CommandLine.arguments[1]))
        let format = f.processingFormat
        let converter = Resampler()
        let out = FileHandle.standardOutput
        var t = 0
        while f.framePosition < f.length {
            let buf = AVAudioPCMBuffer(pcmFormat:format,frameCapacity:480)!
            try f.read(into:buf)
            var timing = CMSampleTimingInfo(duration:CMTime(value:1,timescale:48000),presentationTimeStamp:CMTime(value:Int64(t),timescale:48000),decodeTimeStamp:.invalid)
            var sb: CMSampleBuffer?
            precondition(CMSampleBufferCreate(allocator:nil,dataBuffer:nil,dataReady:false,makeDataReadyCallback:nil,refcon:nil,formatDescription:format.formatDescription,sampleCount:Int(buf.frameLength),sampleTimingEntryCount:1,sampleTimingArray:&timing,sampleSizeEntryCount:0,sampleSizeArray:nil,sampleBufferOut:&sb)==0)
            precondition(CMSampleBufferSetDataBufferFromAudioBufferList(sb!,blockBufferAllocator:nil,blockBufferMemoryAllocator:nil,flags:0,bufferList:buf.audioBufferList)==0)
            CMSampleBufferSetDataReady(sb!)
            t += Int(buf.frameLength)
            let pcm = converter.convert(sb!)!
            if pcm.isEmpty { continue }
            let header:[UInt32] = [0,UInt32(pcm.count/4),UInt32(t/48),0]
            out.write(header.withUnsafeBytes { Data($0) })
            out.write(pcm)
        }
    }
}
