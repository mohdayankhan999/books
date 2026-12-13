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
    books[url.lastPathComponent] = Book(pages: (0..<doc.pageCount).map { doc.page(at: $0)?.string ?? "" }, headings: headings)
}
FileHandle.standardOutput.write(try JSONEncoder().encode(books))
