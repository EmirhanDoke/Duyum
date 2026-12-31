import AppKit
let folder = CommandLine.arguments[1]
for sz in [16,32,128,256,512] {
    for scale in [1,2] {
        let n = sz * scale
        let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil,pixelsWide:n,pixelsHigh:n,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep:bitmap)
        let ctx = NSGraphicsContext.current!.cgContext
        ctx.scaleBy(x:CGFloat(n)/1024,y:CGFloat(n)/1024)
        let rect = NSRect(x:94,y:94,width:836,height:836)
        let tile = NSBezierPath(roundedRect:rect,xRadius:193,yRadius:193)
        NSGradient(starting:NSColor(srgbRed:0.28,green:0.19,blue:0.79,alpha:1),ending:NSColor(srgbRed:0.52,green:0.46,blue:1,alpha:1))!.draw(in:tile,angle:65)
        for (i,h) in [146,341,528,274,418,176].enumerated() {
            (i == 4 ? NSColor(srgbRed:0.53,green:1,blue:0.88,alpha:1) : .white).setFill()
            NSBezierPath(roundedRect:NSRect(x:223+i*102,y:512-h/2,width:68,height:h),xRadius:34,yRadius:34).fill()
        }
        NSGraphicsContext.restoreGraphicsState()
        let file = "icon_\(sz)x\(sz)" + (scale == 1 ? "" : "@2x") + ".png"
        try! bitmap.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:folder+"/"+file))
    }
}
