import AppKit
import WebKit

// Usage: swift svg2png.swift input.svg output.png [scale]
let args = CommandLine.arguments
let input = URL(fileURLWithPath: args[1])
let output = URL(fileURLWithPath: args[2])
let scale = args.count > 3 ? Double(args[3]) ?? 2.0 : 2.0

guard let image = NSImage(contentsOf: input) else {
    FileHandle.standardError.write("cannot load svg\n".data(using: .utf8)!)
    exit(1)
}
let size = image.size
let w = Int(size.width * scale), h = Int(size.height * scale)
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8,
                           samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                           colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
rep.size = size
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
NSColor.white.setFill()
NSRect(origin: .zero, size: size).fill()
image.draw(in: NSRect(origin: .zero, size: size))
NSGraphicsContext.restoreGraphicsState()
try! rep.representation(using: .png, properties: [:])!.write(to: output)
print("wrote \(output.path) \(w)x\(h)")
