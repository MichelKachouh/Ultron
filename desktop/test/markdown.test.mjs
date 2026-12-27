import test from 'node:test';
import assert from 'node:assert/strict';
import { renderMarkdown } from '../renderer/markdown.js';

test('escapes raw HTML and script', () => {
  const html = renderMarkdown('<img src=x onerror=alert(1)> <script>alert(2)</script>');
  assert.ok(!html.includes('<img') && !html.includes('<script'));
  assert.ok(html.includes('&lt;script&gt;'));
});
test('never produces links or images', () => {
  const html = renderMarkdown('[click](javascript:alert(1)) ![x](http://evil/x.png)');
  assert.ok(!/<a\s|<img/.test(html));
});
test('renders the supported subset', () => {
  const html = renderMarkdown('**bold** and *em* and `code`\n\n- one\n- two\n\n```\n<b>x</b>\n```');
  assert.ok(html.includes('<strong>bold</strong>') && html.includes('<em>em</em>') && html.includes('<code>code</code>'));
  assert.ok(html.includes('<ul><li>one</li><li>two</li></ul>'));
  assert.ok(html.includes('<pre><code>&lt;b&gt;x&lt;/b&gt;</code></pre>'));
});
test('handles empty and non-string input', () => {
  assert.equal(renderMarkdown(''), '<p></p>');
  assert.equal(renderMarkdown(null), '<p></p>');
});
