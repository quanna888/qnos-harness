

def test_tra_cuu_bac_cau_qua_luot_trong_cung_phien():
    """File đọc ở lượt trước vẫn trong ngữ cảnh — không được tính là chưa tra."""
    from llmops.turn_traces import _Scanner, _writes_pairs

    q = _Scanner()
    q.reads = []
    q.writes = [("/vault/06 Ontology/x.md", 0)]

    no_bridge = _writes_pairs(q)
    assert no_bridge[0][1] == ""

    has_bridge = _writes_pairs(q, ["đã đọc _registry.md"])
    assert "_registry.md" in has_bridge[0][1]
