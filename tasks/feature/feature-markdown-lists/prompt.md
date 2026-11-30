The `mdr` package renders a small markdown subset to HTML with `mdr.render(text)`. Add lists. Existing behaviour (headings, paragraphs, inline `**bold**` / `*em*`, escaping) must stay as it is.

**List items.** A line made of optional leading spaces, a marker, one or more spaces, and the item text is a list item. The marker is `-` or `*` (bullet) or digits followed by a dot such as `1.` (numbered). The number itself is ignored. Item text goes through the same inline formatting and escaping as paragraph text.

**Blocks.** A run of consecutive list-item lines forms one list block. A blank line, a heading line or any other text line ends the run; a text line right after an item is *not* a continuation of the item but starts a paragraph. Likewise an item line directly after paragraph text ends that paragraph and starts a list.

**Nesting.** Indentation is the number of leading spaces. Keep a stack of open lists, each with the indentation of its first item. For each item with indentation `n`:
1. If no list is open, open a new one with indentation `n`.
2. Otherwise first close open lists while there is more than one open and the innermost has indentation greater than `n` (the outermost list is never closed this way).
3. Let `L` be the innermost open list. If `n` is greater than `L`'s indentation, open a new list with indentation `n` nested inside the last item of `L`. Otherwise add the item to `L` as a sibling (this includes `n` smaller than the outermost indentation).

A list is ordered (`<ol>`) if its first item uses a numbered marker, else bullet (`<ul>`), regardless of the markers of later items.

**Output.** Each element is on its own line, no indentation. An item without sub-list is `<li>text</li>`. An item with a sub-list is `<li>text`, then the nested list on the following lines, then `</li>`. Example:

```
- a
  - b
- c
```
renders as
```
<ul>
<li>a
<ul>
<li>b</li>
</ul>
</li>
<li>c</li>
</ul>
```
Top-level blocks are separated by a single newline, as today.
