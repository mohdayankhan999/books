import Foundation
import PDFKit

struct Heading: Codable {
    let title: String
    let page: Int
    let depth: Int
}
struct Book: Codable {
    let pages: [String]
    let headings: [Heading]
    let footerOffsets: [Int?]
}
var books = [String: Book]()
for path in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: path)
    guard let doc = PDFDocument(url: url), let root = doc.outlineRoot else { fatalError("Missing outline") }
    var headings = [Heading]()
    func walk(_ node: PDFOutline, depth: Int) {
        for i in 0..<node.numberOfChildren {
            guard let child = node.child(at: i) else { continue }
            if let page = child.destination?.page, let title = child.label {
                headings.append(Heading(title: title, page: doc.index(for: page) + 1, depth: depth))
            }
            walk(child, depth: depth + 1)
        }
    }
    walk(root, depth: 0)
    var pages = [String]()
    var footerOffsets = [Int?]()
    for number in 1...doc.pageCount {
        autoreleasepool {
            let page = doc.page(at: number - 1)!
            let text = page.string ?? ""
            pages.append(text)
            // Identify the printed page number by its position, even when the
            // PDF text stream puts the footer between two blocks of body text.
            let box = page.bounds(for: .mediaBox)
            let footer = CGRect(x: box.midX - 16, y: box.minY, width: 32, height: 44)
            guard let selection = page.selection(for: footer),
                  selection.string?.trimmingCharacters(in: .whitespacesAndNewlines) == String(number),
                  selection.numberOfTextRanges(on: page) > 0,
                  let range = Range(selection.range(at: 0, on: page), in: text),
                  let digits = text[range].range(of: String(number)) else {
                footerOffsets.append(nil)
                return
            }
            footerOffsets.append(text.unicodeScalars.distance(from: text.startIndex, to: digits.lowerBound))
        }
    }
    books[url.lastPathComponent] = Book(pages: pages, headings: headings, footerOffsets: footerOffsets)
}
FileHandle.standardOutput.write(try JSONEncoder().encode(books))
