/**
 * docx_builder.js — Professional Word document builder using docx-js.
 *
 * Reads JSON from stdin: { "title": "...", "blocks": [...], "path": "..." }
 * Writes .docx to the specified path.
 * Outputs JSON to stdout: { "success": true, "path": "...", "size": N }
 *                      or { "success": false, "error": "..." }
 */

const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, LevelFormat, HeadingLevel,
  BorderStyle, WidthType, ShadingType, PageNumber, PageBreak,
  Bookmark, InternalHyperlink,
  TabStopType,
} = require("docx");

// ---------------------------------------------------------------------------
// Design tokens
// ---------------------------------------------------------------------------

const PAGE_WIDTH = 12240;   // US Letter 8.5" in DXA
const PAGE_HEIGHT = 15840;  // US Letter 11" in DXA
const MARGIN = 1440;        // 1 inch in DXA
const CONTENT_WIDTH = PAGE_WIDTH - MARGIN * 2; // 9360 DXA

// Brand palette
const ACCENT        = "2E75B6";  // Primary accent (steel blue)
const ACCENT_DARK   = "1F4E79";  // Dark blue for headings
const ACCENT_MID    = "5B9BD5";  // Medium blue for H2 accents
const ACCENT_LIGHT  = "D6E4F0";  // Light blue tint for callout backgrounds
const ACCENT_PALE   = "EDF3FA";  // Very light blue for subtle shading
const WHITE         = "FFFFFF";
const GRAY_50       = "F8F9FA";  // Near-white for alternating rows
const GRAY_100      = "F2F2F2";  // Light gray
const GRAY_200      = "E5E5E5";  // Medium-light gray
const GRAY_300      = "D9D9D9";  // Rules and dividers
const GRAY_400      = "BFBFBF";  // Borders
const GRAY_600      = "888888";  // Muted text
const GRAY_700      = "666666";  // Secondary text
const BLACK         = "000000";

// Reusable border definitions
const CELL_MARGINS = { top: 80, bottom: 80, left: 120, right: 120 };
const TABLE_BORDER = { style: BorderStyle.SINGLE, size: 1, color: GRAY_400 };
const TABLE_BORDERS = { top: TABLE_BORDER, bottom: TABLE_BORDER, left: TABLE_BORDER, right: TABLE_BORDER };
const NO_BORDER = { style: BorderStyle.NONE, size: 0, color: WHITE };
const NO_BORDERS = { top: NO_BORDER, bottom: NO_BORDER, left: NO_BORDER, right: NO_BORDER };

// Heading level → HeadingLevel enum
const HEADING_MAP = {
  1: HeadingLevel.HEADING_1,
  2: HeadingLevel.HEADING_2,
  3: HeadingLevel.HEADING_3,
  4: HeadingLevel.HEADING_4,
  5: HeadingLevel.HEADING_5,
  6: HeadingLevel.HEADING_6,
};

// Heading font sizes (half-points)
const HEADING_SIZES = { 1: 36, 2: 28, 3: 24, 4: 22, 5: 20, 6: 20 };

// Page properties
const PAGE_PROPS = {
  page: {
    size: { width: PAGE_WIDTH, height: PAGE_HEIGHT },
    margin: { top: MARGIN, right: MARGIN, bottom: MARGIN, left: MARGIN },
  },
};

// ---------------------------------------------------------------------------
// Inline segment → TextRun helpers
// ---------------------------------------------------------------------------

function segmentsToRuns(segments, overrides) {
  if (!segments || segments.length === 0) return [new TextRun({ text: "", font: "Arial", ...overrides })];
  return segments.map(seg => new TextRun({
    text: seg.text || "",
    bold: !!seg.bold,
    italics: !!seg.italic,
    strike: !!seg.strikethrough,
    font: "Arial",
    ...overrides,
  }));
}

// ---------------------------------------------------------------------------
// Block builders
// ---------------------------------------------------------------------------

let bookmarkCounter = 0;

function buildHeading(block) {
  const level = Math.min(Math.max(block.level || 1, 1), 6);
  const bookmarkId = `heading_${bookmarkCounter++}`;
  const isH1 = level === 1;
  const isH2 = level === 2;

  // Wrap heading text in a bookmark for TOC linking
  const runs = segmentsToRuns(block.segments, { color: ACCENT_DARK });
  const bookmarkedRuns = [new Bookmark({ id: bookmarkId, children: runs })];

  const paragraphConfig = {
    heading: HEADING_MAP[level],
    children: bookmarkedRuns,
    spacing: { before: isH1 ? 400 : 280, after: isH1 ? 200 : 160 },
  };

  // H1: thick blue bottom border (section divider feel)
  if (isH1) {
    paragraphConfig.border = {
      bottom: { style: BorderStyle.SINGLE, size: 8, color: ACCENT, space: 6 },
    };
  }

  // H2: left accent bar (colored sidebar indicator)
  if (isH2) {
    paragraphConfig.border = {
      left: { style: BorderStyle.SINGLE, size: 12, color: ACCENT_MID, space: 8 },
    };
  }

  // Store bookmark for TOC building
  block._bookmarkId = bookmarkId;

  return new Paragraph(paragraphConfig);
}

function buildParagraph(block) {
  return new Paragraph({
    children: segmentsToRuns(block.segments),
    spacing: { after: 160, line: 276 },
  });
}

function buildBullet(block) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    children: segmentsToRuns(block.segments),
    spacing: { after: 80 },
  });
}

function buildNumbered(block) {
  return new Paragraph({
    numbering: { reference: "numbers", level: 0 },
    children: segmentsToRuns(block.segments),
    spacing: { after: 80 },
  });
}

function buildPageBreak() {
  return new Paragraph({ children: [new PageBreak()] });
}

function buildTable(block) {
  const headers = block.headers || [];
  const rows = block.rows || [];
  const numCols = Math.max(headers.length, ...rows.map(r => r.length), 1);

  const colWidth = Math.floor(CONTENT_WIDTH / numCols);
  const columnWidths = Array(numCols).fill(colWidth);
  columnWidths[numCols - 1] = CONTENT_WIDTH - colWidth * (numCols - 1);

  // Header row — dark accent background, white bold text
  const headerRow = new TableRow({
    tableHeader: true,
    children: Array.from({ length: numCols }, (_, i) => {
      const text = (headers[i] || "").toString();
      return new TableCell({
        borders: TABLE_BORDERS,
        width: { size: columnWidths[i], type: WidthType.DXA },
        shading: { fill: ACCENT_DARK, type: ShadingType.CLEAR },
        margins: CELL_MARGINS,
        children: [new Paragraph({
          children: [new TextRun({ text, bold: true, font: "Arial", color: WHITE, size: 22 })],
        })],
      });
    }),
  });

  // Data rows — alternating shading for readability
  const dataRows = rows.map((row, ri) =>
    new TableRow({
      children: Array.from({ length: numCols }, (_, i) => {
        const text = (row[i] || "").toString();
        return new TableCell({
          borders: TABLE_BORDERS,
          width: { size: columnWidths[i], type: WidthType.DXA },
          shading: ri % 2 === 1 ? { fill: GRAY_50, type: ShadingType.CLEAR } : undefined,
          margins: CELL_MARGINS,
          children: [new Paragraph({
            children: [new TextRun({ text, font: "Arial", size: 22 })],
          })],
        });
      }),
    })
  );

  return new Table({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA },
    columnWidths,
    rows: [headerRow, ...dataRows],
  });
}

// Section divider — styled horizontal rule
function buildSectionDivider() {
  return new Paragraph({
    spacing: { before: 240, after: 240 },
    border: {
      bottom: { style: BorderStyle.SINGLE, size: 4, color: GRAY_300, space: 1 },
    },
    children: [],
  });
}

// ---------------------------------------------------------------------------
// Cover page
// ---------------------------------------------------------------------------

function buildCoverSection(title, todayStr, subtitle) {
  const children = [];

  // Top colored band — full-width accent bar using a table
  children.push(new Table({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA },
    columnWidths: [CONTENT_WIDTH],
    rows: [new TableRow({
      height: { value: 600, rule: "exact" },
      children: [new TableCell({
        borders: NO_BORDERS,
        width: { size: CONTENT_WIDTH, type: WidthType.DXA },
        shading: { fill: ACCENT, type: ShadingType.CLEAR },
        children: [new Paragraph({ children: [] })],
      })],
    })],
  }));

  // Spacer to push title to ~35% down page
  for (let i = 0; i < 6; i++) {
    children.push(new Paragraph({ spacing: { after: 300 }, children: [] }));
  }

  // Thin accent rule above title
  children.push(new Paragraph({
    spacing: { after: 300 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: ACCENT_MID, space: 1 } },
    children: [],
  }));

  // Document title — large, bold, dark blue
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 300 },
    children: [new TextRun({
      text: title || "Document",
      font: "Arial",
      size: 60,  // 30pt
      bold: true,
      color: ACCENT_DARK,
    })],
  }));

  // Thick accent rule below title
  children.push(new Paragraph({
    spacing: { after: 500 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: ACCENT_MID, space: 1 } },
    children: [],
  }));

  // Date
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 120 },
    children: [new TextRun({
      text: todayStr,
      font: "Arial",
      size: 26,
      color: GRAY_700,
    })],
  }));

  // Spacer
  children.push(new Paragraph({ spacing: { after: 200 }, children: [] }));

  // Cover page tagline (user-specified subtitle)
  if (subtitle) {
    children.push(new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({
        text: subtitle.toUpperCase(),
        font: "Arial",
        size: 20,
        color: GRAY_600,
        characterSpacing: 120,
      })],
    }));
  }

  // Push to bottom — bottom accent band
  for (let i = 0; i < 6; i++) {
    children.push(new Paragraph({ spacing: { after: 300 }, children: [] }));
  }

  children.push(new Table({
    width: { size: CONTENT_WIDTH, type: WidthType.DXA },
    columnWidths: [CONTENT_WIDTH],
    rows: [new TableRow({
      height: { value: 300, rule: "exact" },
      children: [new TableCell({
        borders: NO_BORDERS,
        width: { size: CONTENT_WIDTH, type: WidthType.DXA },
        shading: { fill: ACCENT_DARK, type: ShadingType.CLEAR },
        children: [new Paragraph({ children: [] })],
      })],
    })],
  }));

  return {
    properties: {
      page: {
        size: { width: PAGE_WIDTH, height: PAGE_HEIGHT },
        margin: { top: 720, right: MARGIN, bottom: 720, left: MARGIN },
      },
    },
    children,
  };
}

// ---------------------------------------------------------------------------
// Manual TOC (pre-populated with hyperlinks)
// ---------------------------------------------------------------------------

function buildTocSection(headingBlocks, contentHeader, contentFooter) {
  const children = [];

  // TOC title with accent underline
  children.push(new Paragraph({
    spacing: { after: 400 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: ACCENT, space: 6 } },
    children: [new TextRun({
      text: "Table of Contents",
      font: "Arial",
      size: 36,
      bold: true,
      color: ACCENT_DARK,
    })],
  }));

  // Spacer
  children.push(new Paragraph({ spacing: { after: 200 }, children: [] }));

  // Build TOC entries from heading blocks
  for (const h of headingBlocks) {
    const level = Math.min(Math.max(h.level || 1, 1), 3); // Only show H1-H3 in TOC
    if (level > 3) continue;

    const indent = (level - 1) * 360; // Indent H2 and H3
    const plainText = h.text || "";
    const bookmarkId = h._bookmarkId;

    // Style varies by level
    const fontSize = level === 1 ? 24 : 22;
    const isBold = level === 1;
    const textColor = level === 1 ? ACCENT_DARK : (level === 2 ? "333333" : GRAY_700);

    const tocChildren = [];

    if (bookmarkId) {
      tocChildren.push(new InternalHyperlink({
        anchor: bookmarkId,
        children: [new TextRun({
          text: plainText,
          font: "Arial",
          size: fontSize,
          bold: isBold,
          color: textColor,
        })],
      }));
    } else {
      tocChildren.push(new TextRun({
        text: plainText,
        font: "Arial",
        size: fontSize,
        bold: isBold,
        color: textColor,
      }));
    }

    children.push(new Paragraph({
      spacing: { after: level === 1 ? 160 : 100 },
      indent: { left: indent },
      // Subtle bottom border on H1 entries for visual grouping
      ...(level === 1 ? {
        border: { bottom: { style: BorderStyle.SINGLE, size: 1, color: GRAY_200, space: 4 } },
      } : {}),
      children: tocChildren,
    }));
  }

  return {
    properties: { ...PAGE_PROPS },
    headers: { default: contentHeader },
    footers: { default: contentFooter },
    children,
  };
}

// ---------------------------------------------------------------------------
// Header and footer builders
// ---------------------------------------------------------------------------

function buildContentHeader(title, todayStr) {
  return new Header({
    children: [
      new Paragraph({
        spacing: { after: 0 },
        border: {
          bottom: { style: BorderStyle.SINGLE, size: 6, color: ACCENT, space: 6 },
        },
        tabStops: [{ type: TabStopType.RIGHT, position: CONTENT_WIDTH }],
        children: [
          new TextRun({ text: title || "Document", font: "Arial", size: 18, color: ACCENT_DARK, bold: true }),
          new TextRun({ text: "\t", font: "Arial" }),
          new TextRun({ text: todayStr, font: "Arial", size: 18, color: GRAY_600 }),
        ],
      }),
    ],
  });
}

function buildContentFooter() {
  return new Footer({
    children: [
      new Paragraph({
        alignment: AlignmentType.CENTER,
        border: {
          top: { style: BorderStyle.SINGLE, size: 3, color: GRAY_300, space: 6 },
        },
        children: [
          new TextRun({ text: "Page ", font: "Arial", size: 18, color: GRAY_600 }),
          new TextRun({ children: [PageNumber.CURRENT], font: "Arial", size: 18, color: GRAY_600 }),
        ],
      }),
    ],
  });
}

// ---------------------------------------------------------------------------
// Build document
// ---------------------------------------------------------------------------

function buildDocument(title, blocks, subtitle) {
  // Reset bookmark counter
  bookmarkCounter = 0;

  const todayStr = new Date().toLocaleDateString("en-US", {
    year: "numeric", month: "long", day: "numeric",
  });

  const contentHeader = buildContentHeader(title, todayStr);
  const contentFooter = buildContentFooter();

  // --- First pass: build content and collect heading bookmarks ---
  const children = [];
  const headingBlocks = [];

  for (const block of blocks) {
    switch (block.type) {
      case "heading":
        children.push(buildHeading(block));
        headingBlocks.push(block);
        break;
      case "paragraph":
        children.push(buildParagraph(block));
        break;
      case "bullet":
        children.push(buildBullet(block));
        break;
      case "numbered":
        children.push(buildNumbered(block));
        break;
      case "table":
        children.push(buildTable(block));
        children.push(new Paragraph({ spacing: { after: 160 }, children: [] }));
        break;
      case "page_break":
        children.push(buildSectionDivider());
        break;
      default:
        if (block.text) {
          children.push(new Paragraph({
            children: [new TextRun({ text: block.text, font: "Arial" })],
          }));
        }
    }
  }

  // --- Heading style definitions (outlineLevel for Word's built-in TOC) ---
  const paragraphStyles = [];
  for (let i = 1; i <= 6; i++) {
    paragraphStyles.push({
      id: `Heading${i}`,
      name: `Heading ${i}`,
      basedOn: "Normal",
      next: "Normal",
      quickFormat: true,
      run: { size: HEADING_SIZES[i], bold: true, font: "Arial", color: ACCENT_DARK },
      paragraph: {
        spacing: { before: i === 1 ? 400 : 280, after: i === 1 ? 200 : 160 },
        outlineLevel: i - 1,
      },
    });
  }

  // --- Assemble multi-section document ---
  // Need a second header/footer instance for the TOC section (docx-js requires
  // unique object references per section).
  const tocHeader = buildContentHeader(title, todayStr);
  const tocFooter = buildContentFooter();

  const doc = new Document({
    styles: {
      default: {
        document: {
          run: { font: "Arial", size: 24 },
        },
      },
      paragraphStyles,
    },
    numbering: {
      config: [
        {
          reference: "bullets",
          levels: [{
            level: 0,
            format: LevelFormat.BULLET,
            text: "\u2022",
            alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 720, hanging: 360 } } },
          }],
        },
        {
          reference: "numbers",
          levels: [{
            level: 0,
            format: LevelFormat.DECIMAL,
            text: "%1.",
            alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 720, hanging: 360 } } },
          }],
        },
      ],
    },
    sections: [
      // Section 1: Cover page (no header/footer)
      buildCoverSection(title, todayStr, subtitle),
      // Section 2: Table of Contents (pre-populated, clickable)
      buildTocSection(headingBlocks, tocHeader, tocFooter),
      // Section 3: Document body
      {
        properties: { ...PAGE_PROPS },
        headers: { default: contentHeader },
        footers: { default: contentFooter },
        children,
      },
    ],
  });

  return doc;
}

// ---------------------------------------------------------------------------
// Main
// ---------------------------------------------------------------------------

async function main() {
  let input = "";
  for await (const chunk of process.stdin) {
    input += chunk;
  }

  let payload;
  try {
    payload = JSON.parse(input);
  } catch (e) {
    process.stdout.write(JSON.stringify({ success: false, error: `Invalid JSON input: ${e.message}` }));
    process.exit(1);
  }

  const { title = "", subtitle = "", blocks = [], path } = payload;

  if (!path) {
    process.stdout.write(JSON.stringify({ success: false, error: "No output path specified" }));
    process.exit(1);
  }

  if (!blocks.length) {
    process.stdout.write(JSON.stringify({ success: false, error: "No content blocks provided" }));
    process.exit(1);
  }

  try {
    const doc = buildDocument(title, blocks, subtitle);
    const buffer = await Packer.toBuffer(doc);
    fs.writeFileSync(path, buffer);
    const stats = fs.statSync(path);
    process.stdout.write(JSON.stringify({ success: true, path, size: stats.size }));
  } catch (e) {
    process.stdout.write(JSON.stringify({ success: false, error: e.message }));
    process.exit(1);
  }
}

main();
