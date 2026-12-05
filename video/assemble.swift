// Build an H.264 .mp4 from still frames (PNG) and one narration audio file.
// usage: swift assemble.swift <storyboard.tsv> <audio.(aiff|m4a|wav)|-> <out.mp4>
// storyboard.tsv: one line per shot: <png path>\t<seconds>
import AVFoundation
import AppKit

let args = CommandLine.arguments
guard args.count == 4 else { print("usage: assemble <storyboard.tsv> <audio|-> <out.mp4>"); exit(2) }
let shots: [(String, Double)] = try! String(contentsOfFile: args[1], encoding: .utf8)
    .split(separator: "\n").compactMap { line in
        let p = line.split(separator: "\t"); guard p.count == 2, let s = Double(p[1]) else { return nil }
        return (String(p[0]), s)
    }
let W = 1920, H = 1080, fps: Int32 = 30
let videoOnly = URL(fileURLWithPath: args[3] + ".video.mp4")
try? FileManager.default.removeItem(at: videoOnly)
let writer = try! AVAssetWriter(outputURL: videoOnly, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [
    AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H])
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
writer.add(input); writer.startWriting(); writer.startSession(atSourceTime: .zero)

func buffer(_ path: String) -> CVPixelBuffer {
    let img = NSImage(contentsOfFile: path)!
    var pb: CVPixelBuffer?
    CVPixelBufferCreate(nil, W, H, kCVPixelFormatType_32ARGB, nil, &pb)
    CVPixelBufferLockBaseAddress(pb!, [])
    let ctx = CGContext(data: CVPixelBufferGetBaseAddress(pb!), width: W, height: H, bitsPerComponent: 8,
        bytesPerRow: CVPixelBufferGetBytesPerRow(pb!), space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue)!
    ctx.setFillColor(NSColor.black.cgColor); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
    var rect = CGRect(x: 0, y: 0, width: img.size.width, height: img.size.height)
    let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
    let s = min(Double(W) / Double(cg.width), Double(H) / Double(cg.height))
    let w = Double(cg.width) * s, h = Double(cg.height) * s
    ctx.interpolationQuality = .high
    ctx.draw(cg, in: CGRect(x: (Double(W) - w) / 2, y: (Double(H) - h) / 2, width: w, height: h))
    CVPixelBufferUnlockBaseAddress(pb!, [])
    return pb!
}

var frame: Int64 = 0
for (path, seconds) in shots {
    let pb = buffer(path)
    let n = Int64(seconds * Double(fps))
    for _ in 0..<n {
        while !input.isReadyForMoreMediaData { usleep(1000) }
        adaptor.append(pb, withPresentationTime: CMTime(value: frame, timescale: fps)); frame += 1
    }
}
input.markAsFinished()
let done = DispatchSemaphore(value: 0)
writer.finishWriting { done.signal() }; done.wait()

let out = URL(fileURLWithPath: args[3]); try? FileManager.default.removeItem(at: out)
let comp = AVMutableComposition()
let v = AVURLAsset(url: videoOnly)
let vt = comp.addMutableTrack(withMediaType: .video, preferredTrackID: kCMPersistentTrackID_Invalid)!
try! vt.insertTimeRange(CMTimeRange(start: .zero, duration: v.duration), of: v.tracks(withMediaType: .video)[0], at: .zero)
if args[2] != "-" {
    let a = AVURLAsset(url: URL(fileURLWithPath: args[2]))
    let at = comp.addMutableTrack(withMediaType: .audio, preferredTrackID: kCMPersistentTrackID_Invalid)!
    let d = CMTimeMinimum(a.duration, v.duration)
    try! at.insertTimeRange(CMTimeRange(start: .zero, duration: d), of: a.tracks(withMediaType: .audio)[0], at: .zero)
}
let export = AVAssetExportSession(asset: comp, presetName: AVAssetExportPresetHighestQuality)!
export.outputURL = out; export.outputFileType = .mp4
export.exportAsynchronously { done.signal() }; done.wait()
print(export.status == .completed ? "wrote \(out.path) \(Double(frame)/Double(fps))s" : "export failed: \(String(describing: export.error))")
try? FileManager.default.removeItem(at: videoOnly)
