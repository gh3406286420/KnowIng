/**
 * Lightweight markdown-to-HTML renderer.
 * Handles: headings, bold, italic, code blocks, inline code, lists, links, tables, paragraphs, horizontal rules.
 * Safe: escapes raw HTML first.
 */
export function renderMarkdown(md) {
  if (!md) return ''
  // Escape HTML
  let html = md
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

  // Code blocks (```...```)
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => {
    return `<pre><code class="language-${lang || ''}">${code.trim()}</code></pre>`
  })

  // Tables (header | separator | data rows)
  html = html.replace(/(^\|.+\|\n\|[-: |]+\|\n(?:^\|.+\|\n?)+)/gm, (table) => {
    const lines = table.trim().split('\n')
    const parseRow = (line) => line.replace(/^\||\|$/g, '').split('|').map(c => c.trim())
    const sepCells = parseRow(lines[1])
    const aligns = sepCells.map(c => {
      if (c.startsWith(':') && c.endsWith(':')) return 'center'
      if (c.endsWith(':')) return 'right'
      return 'left'
    })
    const thead = '<tr>' + parseRow(lines[0]).map((c, i) =>
      `<th${aligns[i] === 'left' ? '' : ` style="text-align:${aligns[i]}"`}>${c}</th>`
    ).join('') + '</tr>'
    const tbody = lines.slice(2).map(row =>
      '<tr>' + parseRow(row).map((c, i) =>
        `<td${aligns[i] === 'left' ? '' : ` style="text-align:${aligns[i]}"`}>${c}</td>`
      ).join('') + '</tr>'
    ).join('')
    return `<div class="table-wrapper"><table><thead>${thead}</thead><tbody>${tbody}</tbody></table></div>`
  })

  // Inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>')

  // Bold and italic
  html = html.replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>')

  // Headings
  html = html.replace(/^###### (.+)$/gm, '<h6>$1</h6>')
  html = html.replace(/^##### (.+)$/gm, '<h5>$1</h5>')
  html = html.replace(/^#### (.+)$/gm, '<h4>$1</h4>')
  html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>')
  html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>')
  html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>')

  // Horizontal rules
  html = html.replace(/^(---|\*\*\*|___)\s*$/gm, '<hr>')

  // Unordered lists
  html = html.replace(/^[\-\*] (.+)$/gm, '<li>$1</li>')
  html = html.replace(/(<li>.*<\/li>(\n?<li>.*<\/li>)*)/g, '<ul>$1</ul>')

  // Ordered lists
  html = html.replace(/^\d+\. (.+)$/gm, '<li>$1</li>')
  // Merge consecutive <li> blocks that aren't already in a list
  html = html.replace(/((?:<li>.*<\/li>\n?)+)/g, (match) => {
    if (match.includes('<ul>')) return match
    return `<ol>${match.trim()}</ol>`
  })

  // Links
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')

  // Blockquotes
  html = html.replace(/^&gt; (.+)$/gm, '<blockquote>$1</blockquote>')
  // Merge consecutive blockquotes
  html = html.replace(/(<blockquote>.*<\/blockquote>\n?)+/g, (match) => {
    const lines = match.match(/<blockquote>(.*?)<\/blockquote>/g)
    if (!lines || lines.length <= 1) return match
    const content = lines.map(l => l.replace(/<\/?blockquote>/g, '')).join('<br>')
    return `<blockquote>${content}</blockquote>`
  })

  // Paragraphs: wrap remaining text blocks
  html = html.replace(/\n\n+/g, '</p><p>')
  html = '<p>' + html + '</p>'
  // Clean up empty paragraphs and orphaned tags
  html = html.replace(/<p>\s*<\/p>/g, '')
  html = html.replace(/<p>(<h[1-6]>)/g, '$1')
  html = html.replace(/(<\/h[1-6]>)<\/p>/g, '$1')
  html = html.replace(/<p>(<pre>)/g, '$1')
  html = html.replace(/(<\/pre>)<\/p>/g, '$1')
  html = html.replace(/<p>(<ul>)/g, '$1')
  html = html.replace(/(<\/ul>)<\/p>/g, '$1')
  html = html.replace(/<p>(<ol>)/g, '$1')
  html = html.replace(/(<\/ol>)<\/p>/g, '$1')
  html = html.replace(/<p>(<blockquote>)/g, '$1')
  html = html.replace(/(<\/blockquote>)<\/p>/g, '$1')
  html = html.replace(/<p>(<hr>)<\/p>/g, '$1')

  return html
}