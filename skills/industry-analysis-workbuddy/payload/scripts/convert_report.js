// convert_report.js - Markdown → docx converter with proper table rendering
// Usage: node convert_report.js <input.md> <output.docx>

const fs = require("fs");
const path = require("path");

const input = process.argv[2];
const output = process.argv[3];

if (!input || !output) {
  console.log("[用法] node convert_report.js <input.md> <output.docx>");
  console.log("[示例] node convert_report.js Shaping/新能源汽车_行业分析报告_2026-07-18.md Shaping/新能源汽车_行业分析报告_2026-07-18.docx");
  process.exit(1);
}

if (!fs.existsSync(input)) {
  console.error(`[错误] 输入文件不存在：${input}`);
  console.error("[建议] 请先完成报告合并步骤（build_report.py --mode merge）");
  process.exit(1);
}

const outputDir = path.dirname(output);
if (!fs.existsSync(outputDir)) {
  fs.mkdirSync(outputDir, { recursive: true });
}

// Check docx dependency
try {
  require.resolve("docx");
} catch (e) {
  console.error("[错误] 'docx' 包未安装");
  console.error("[建议] 在 scripts/ 目录下运行: npm install docx");
  process.exit(1);
}

const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  HeadingLevel, AlignmentType, BorderStyle, WidthType, Header, Footer,
  PageNumber, ShadingType, ImageRun
} = require("docx");

const md = fs.readFileSync(input, "utf-8");
const rawLines = md.split("\n");

// Strip \r from Windows line endings
const lines = rawLines.map(l => l.replace(/\r$/, ""));

const PAGE_WIDTH = 11906;
const MARGIN = 1300;
const CONTENT_WIDTH = PAGE_WIDTH - MARGIN * 2;

// Styles
const styles = {
  default: { document: { run: { font: "Microsoft YaHei", size: 21 } } },
  paragraphStyles: [
    { id: "Heading1", name: "Heading 1", quickFormat: true,
      run: { size: 36, bold: true, font: "Microsoft YaHei", color: "1F4E79" },
      paragraph: { spacing: { before: 360, after: 200 }, outlineLevel: 0 } },
    { id: "Heading2", name: "Heading 2", quickFormat: true,
      run: { size: 28, bold: true, font: "Microsoft YaHei", color: "333333" },
      paragraph: { spacing: { before: 280, after: 160 }, outlineLevel: 1 } },
    { id: "Heading3", name: "Heading 3", quickFormat: true,
      run: { size: 24, bold: true, font: "Microsoft YaHei", color: "444444" },
      paragraph: { spacing: { before: 200, after: 120 }, outlineLevel: 2 } },
  ]
};

const border = { style: BorderStyle.SINGLE, size: 1, color: "BFBFBF" };
const borders = { top: border, bottom: border, left: border, right: border };
const headerShading = { fill: "1F4E79", type: ShadingType.CLEAR };
const altRowShading = { fill: "F5F7FA", type: ShadingType.CLEAR };

function isTableSep(line) {
  if (!line || !line.startsWith("|") || !line.endsWith("|")) return false;
  const cells = line.split("|").slice(1, -1);
  return cells.every(c => /^[-: ]+$/.test(c.trim()));
}

function isTableRow(line) {
  if (!line || !line.startsWith("|") || !line.endsWith("|")) return false;
  return !isTableSep(line);
}

function parseTableRow(line) {
  return line.split("|").slice(1, -1).map(s => s.trim());
}

// Calculate optimal column widths based on content
function calcColWidths(allRows) {
  const colCount = allRows[0].length;
  const charWidth = 110; // approximate DXA per CJK char at 9pt
  const minWidth = 1200;
  const maxWidth = 3000;
  let widths = Array(colCount).fill(0);
  for (const row of allRows) {
    for (let c = 0; c < row.length; c++) {
      widths[c] = Math.max(widths[c], (row[c] || "").length * charWidth);
    }
  }
  widths = widths.map(w => Math.min(Math.max(w, minWidth), maxWidth));
  // Scale to fit content width
  const total = widths.reduce((a, b) => a + b, 0);
  if (total > CONTENT_WIDTH) {
    widths = widths.map(w => Math.floor(w * CONTENT_WIDTH / total));
  }
  return widths;
}

function makeHeaderCell(text, width) {
  return new TableCell({
    borders, shading: headerShading, width: { size: width, type: WidthType.DXA },
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    verticalAlign: "center",
    children: [new Paragraph({ children: [new TextRun({ text, bold: true, color: "FFFFFF", font: "Microsoft YaHei", size: 18 })] })]
  });
}

function makeCell(text, width, isAlt) {
  return new TableCell({
    borders, width: { size: width, type: WidthType.DXA },
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    verticalAlign: "center",
    shading: isAlt ? altRowShading : undefined,
    children: [new Paragraph({ children: [new TextRun({ text, font: "Microsoft YaHei", size: 18 })] })]
  });
}

function parseBold(text) {
  const parts = [];
  const regex = /\*\*(.+?)\*\*/g;
  let lastIdx = 0, match;
  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIdx) parts.push(new TextRun({ text: text.slice(lastIdx, match.index), font: "Microsoft YaHei", size: 21 }));
    parts.push(new TextRun({ text: match[1], bold: true, font: "Microsoft YaHei", size: 21 }));
    lastIdx = match.index + match[0].length;
  }
  if (lastIdx < text.length) parts.push(new TextRun({ text: text.slice(lastIdx), font: "Microsoft YaHei", size: 21 }));
  return parts.length ? parts : [new TextRun({ text, font: "Microsoft YaHei", size: 21 })];
}

// Auto-detect chart images in charts/ directory
const mdDir = path.dirname(path.resolve(input));
const chartsDir = path.join(mdDir, "charts");
let chartImages = [];
try {
  chartImages = fs.readdirSync(chartsDir).filter(f => f.endsWith(".png")).sort();
} catch(e) { /* no charts */ }

const paragraphs = [];
let i = 0;
let tableBuffer = [];

while (i < lines.length) {
  let line = lines[i];

  // Table: collect all consecutive table rows
  if (isTableRow(line)) {
    tableBuffer = [];
    while (i < lines.length && (isTableRow(lines[i]) || isTableSep(lines[i]))) {
      if (isTableRow(lines[i])) tableBuffer.push(parseTableRow(lines[i]));
      i++;
    }
    if (tableBuffer.length >= 1) {
      const colCount = tableBuffer[0].length;
      const colWidths = calcColWidths(tableBuffer);
      const tableWidth = colWidths.reduce((a, b) => a + b, 0);
      
      const headerCells = tableBuffer[0].map((c, idx) => makeHeaderCell(c, colWidths[idx]));
      const rows = [new TableRow({ children: headerCells })];
      for (let r = 1; r < tableBuffer.length; r++) {
        rows.push(new TableRow({
          children: tableBuffer[r].map((c, idx) => makeCell(c, colWidths[idx], r % 2 === 0))
        }));
      }
      paragraphs.push(new Table({
        width: { size: tableWidth, type: WidthType.DXA },
        columnWidths: colWidths,
        rows: rows
      }));
      paragraphs.push(new Paragraph({ spacing: { after: 200 }, children: [] }));
    }
    continue;
  }

  // Skip separator lines (horizontal rules)
  if (line === "---" || line === "***" || line === "___") { i++; continue; }
  if (line === "") { i++; continue; }

  // Heading: ## with leading numbers = sub-heading in chapter
  if (line.startsWith("## ")) {
    paragraphs.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: parseBold(line.slice(3)) }));
  } else if (line.startsWith("# ")) {
    paragraphs.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: parseBold(line.slice(2)) }));
  } else if (line.startsWith("### ")) {
    paragraphs.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: parseBold(line.slice(4)) }));
  } else if (line.startsWith("> ")) {
    // Blockquote style
    paragraphs.push(new Paragraph({
      indent: { left: 400 },
      spacing: { before: 80, after: 80 },
      children: [new TextRun({ text: line.slice(2), italics: true, color: "666666", font: "Microsoft YaHei", size: 18 })],
    }));
  } else if (line.startsWith("- ") || line.startsWith("* ")) {
    paragraphs.push(new Paragraph({
      spacing: { before: 40, after: 40 },
      indent: { left: 400 },
      children: parseBold(line.slice(2)),
    }));
  } else {
    const prefix = line.match(/^(\d+)\.\s/);
    const text = prefix ? line.slice(prefix[0].length) : line;
    paragraphs.push(new Paragraph({
      spacing: { before: 40, after: 40 },
      children: text ? parseBold((prefix ? (prefix[1] + ". ") : "") + text) : parseBold(line || ""),
    }));
  }
  i++;
}

// Insert chart images: walk paragraphs and insert images near relevant content
if (chartImages.length > 0) {
  let insertIdx = -1;
  // Find first table (which is usually the data table)
  for (let idx = 0; idx < paragraphs.length; idx++) {
    const p = paragraphs[idx];
    if (p && p.constructor && p.constructor.name === "Table") {
      insertIdx = idx + 1;
      break;
    }
  }
  // Fallback: insert after heading containing "市场规模" if no table found
  if (insertIdx === -1) {
    for (let idx = 0; idx < paragraphs.length; idx++) {
      const p = paragraphs[idx];
      if (p && p.constructor && p.constructor.name === "Paragraph") {
        try {
          const text = JSON.stringify(p);
          if (text.includes("市场规模")) { insertIdx = idx + 1; break; }
        } catch(e) {}
      }
    }
  }
  if (insertIdx > 0) {
    for (const imgFile of chartImages.reverse()) {
      const imgPath = path.join(chartsDir, imgFile);
      try {
        const imgData = fs.readFileSync(imgPath);
        const imgParagraph = new Paragraph({
          alignment: AlignmentType.CENTER,
          spacing: { before: 200, after: 200 },
          children: [new ImageRun({
            type: "png",
            data: imgData,
            transformation: { width: 500, height: 280 },
            altText: { title: imgFile, description: "行业数据图表", name: imgFile }
          })]
        });
        paragraphs.splice(insertIdx, 0, imgParagraph);
      } catch(e) { console.error(`[警告] 无法嵌入图片 ${imgPath}: ${e.message}`); }
    }
  } else {
    console.log("[提示] 未找到合适的图片插入位置，图片已生成到 charts/ 目录");
  }
}

const doc = new Document({
  styles,
  sections: [{
    properties: {
      page: {
        size: { width: PAGE_WIDTH, height: 16838 },
        margin: { top: 1200, right: MARGIN, bottom: 1200, left: MARGIN },
      }
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "1F4E79", space: 4 } },
          children: [new TextRun({ text: "行业深度分析报告", font: "Microsoft YaHei", size: 16, color: "888888" })]
        })]
      })
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [
            new TextRun({ text: "industry-analysis Skill v1.1 | 第 ", font: "Microsoft YaHei", size: 16, color: "999999" }),
            new TextRun({ children: [PageNumber.CURRENT], font: "Microsoft YaHei", size: 16, color: "999999" }),
            new TextRun({ text: " 页", font: "Microsoft YaHei", size: 16, color: "999999" }),
          ]
        })]
      })
    },
    children: paragraphs,
  }]
});

Packer.toBuffer(doc).then(buffer => {
  fs.writeFileSync(output, buffer);
  console.log(`[OK] .docx 已生成：${output}`);
  console.log(`[统计] 表格: ${paragraphs.filter(p => p instanceof Table).length} 个 | 图片: ${chartImages.length} 张`);
}).catch(err => {
  console.error(`[错误] ${err.message}`);
  process.exit(1);
});
