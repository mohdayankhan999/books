// Emit layout-aware lines for the first two FDE chapters.
import Foundation
import PDFKit
import AppKit

struct Line: Encodable {
    let text: String
    let x, y, width: Double
    let mono: Bool
}
let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
var pages = [Int: [Line]]()
for number in 15...55 {
    let page = doc.page(at: number - 1)!
    var lines = [Line]()
    let selection = page.selection(for: page.bounds(for: .mediaBox))
    for line in selection?.selectionsByLine() ?? [] {
        guard let text = line.string, !text.isEmpty else { continue }
        let box = line.bounds(for: page)
        let font = line.attributedString?.attribute(.font, at: 0, effectiveRange: nil) as? NSFont
        let mono = font?.isFixedPitch == true || ["mono","courier","code"].contains { font?.fontName.lowercased().contains($0) == true }
        lines.append(Line(text: text, x: box.minX, y: box.midY, width: max(1,box.width / Double(text.count)), mono: mono))
    }
    pages[number] = lines
}
FileHandle.standardOutput.write(try JSONEncoder().encode(pages))
