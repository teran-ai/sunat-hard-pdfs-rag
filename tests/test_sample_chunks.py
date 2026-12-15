from scripts.sample_chunks import pick, suspicions


def chunk(cid, num=1, kind="text", n=100, text="R > A\nUna frase completa."):
    return {"chunk_id": cid, "num": num, "kind": kind, "n_tokens": n, "text": text}


def test_suspicions_look_at_size_and_at_the_body_without_its_route():
    assert suspicions(chunk("a")) == []
    assert suspicions(chunk("a", n=49)) == ["< 50 tokens"]
    assert suspicions(chunk("a", n=541), max_tokens=600) == ["> 90% del máximo"]
    assert suspicions(chunk("a", text="R > a\nsigue el título.")) == ["empieza en minúscula"]
    assert suspicions(chunk("a", text="R > A\n(1) Nota del texto (ver anexo)")) == ["termina a mitad de frase"]
    assert suspicions(chunk("a", text="R > A\nCierra entre paréntesis (art. 5.)")) == []


def test_table_rows_are_not_sentences():
    assert suspicions(chunk("t", kind="table", text="R > A\nTabla 1\n\n| a | b |")) == []


def test_pick_keeps_every_table_and_a_fixed_draw():
    chunks = [chunk(f"s{i}", num=2) for i in range(8)] + [chunk(f"r{i}") for i in range(20)] \
        + [chunk("t", kind="table", text="R > A\n| a |")]
    rows = pick(chunks, seed=1)
    reasons = dict((c["chunk_id"], r) for c, r in rows)
    assert reasons["t"] == "tabla"
    assert sum("azar #2" in r for r in reasons.values()) == 5
    assert sum("azar resto" in r for r in reasons.values()) == 10
    assert pick(chunks, seed=1) == rows
