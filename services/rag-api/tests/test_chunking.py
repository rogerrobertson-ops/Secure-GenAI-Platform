from app.chunking import chunk_markdown

DOC = """# Runbook: model server

Intro paragraph.

## Out of memory

The model server restarts when it runs out of memory.

Lower the context size.

```bash
# not a heading
kubectl -n genai get pods
```

## Slow answers

Check CPU throttling.
"""


def test_chunks_follow_headings():
    chunks = chunk_markdown(DOC, "runbooks/model-server.md")
    assert [c.section for c in chunks] == ["Runbook: model server", "Out of memory", "Slow answers"]
    assert all(c.doc_title == "Runbook: model server" for c in chunks)
    assert "kubectl -n genai get pods" in chunks[1].content
    assert "# not a heading" in chunks[1].content


def test_long_sections_are_split():
    body = "\n\n".join(f"Paragraph {i} " + "word " * 40 for i in range(10))
    chunks = chunk_markdown(f"# Title\n\n## Long\n\n{body}", "long.md", max_chars=500)
    assert len(chunks) > 3
    assert all(len(c.content) <= 500 for c in chunks)


def test_hash_is_stable_and_content_sensitive():
    a = chunk_markdown(DOC, "x.md")
    b = chunk_markdown(DOC, "x.md")
    c = chunk_markdown(DOC.replace("CPU", "memory"), "x.md")
    assert [x.content_hash for x in a] == [x.content_hash for x in b]
    assert a[-1].content_hash != c[-1].content_hash
