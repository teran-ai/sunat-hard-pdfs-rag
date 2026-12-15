from scripts.sample_chunks import pick, suspicions


def chunk(cid, num=1, kind="text", n=100, text="R > A\nUna frase completa.", page=1):
    return {"chunk_id": cid, "num": num, "kind": kind, "n_tokens": n, "text": text, "page_start": page}


def test_suspicions_look_at_size_and_at_the_body_without_its_route():
    assert suspicions(chunk("a")) == []
    assert suspicions(chunk("a", n=49)) == ["< 50 tokens"]
    assert suspicions(chunk("a", n=599)) == []                              # a full chunk is not suspicious
    assert suspicions(chunk("a", text="R > a\nsigue el título.")) == ["empieza en minúscula"]
    assert suspicions(chunk("a", text="R > A\nMinistro de Economía y Finanzas")) == []   # no period is fine
    assert suspicions(chunk("a", text="R > A\na) Un ítem de lista.")) == []


def test_table_rows_are_not_sentences():
    assert suspicions(chunk("t", kind="table", text="R > A\nTabla 1\n\n| a | b |")) == []


def test_pick_keeps_the_tables_of_4_p3_and_a_fixed_draw():
    table = "R > A\n| a |"
    chunks = [chunk(f"s{i}", num=2) for i in range(8)] + [chunk(f"r{i}") for i in range(20)] \
        + [chunk("t43", num=4, kind="table", text=table, page=3), chunk("t44", num=4, kind="table", text=table, page=4)] \
        + [chunk(f"t{i}", num=7, kind="table", text=table) for i in range(20)]
    rows = pick(chunks, seed=1)
    reasons = dict((c["chunk_id"], r) for c, r in rows)
    assert reasons["t43"] == "tabla #4 p. 3"
    assert sum(r == "tabla azar" for r in reasons.values()) == 10
    assert sum("azar #2" in r for r in reasons.values()) == 5
    assert sum("azar resto" in r for r in reasons.values()) == 10
    assert pick(chunks, seed=1) == rows
