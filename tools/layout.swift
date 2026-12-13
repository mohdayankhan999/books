// Emit layout-aware lines for paragraph and code detection.
import Foundation
import PDFKit
import AppKit

struct Line: Encodable {
    let text: String
    let x, y, height: Double
}
let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
var pages = [Int: [Line]]()
for number in 1...doc.pageCount {
    autoreleasepool {
    let page = doc.page(at: number - 1)!
    var lines = [Line]()
    let selection = page.selection(for: page.bounds(for: .mediaBox))
    for line in selection?.selectionsByLine() ?? [] {
        guard let text = line.string, !text.isEmpty else { continue }
        let box = line.bounds(for: page)
        lines.append(Line(text: text, x: box.minX, y: box.midY, height: box.height))
    }
    pages[number] = lines
    }
}
FileHandle.standardOutput.write(try JSONEncoder().encode(pages))
