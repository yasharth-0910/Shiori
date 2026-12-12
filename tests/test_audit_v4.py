"""eval/audit_v4.py: matching copy and clustering (invented strings, no documents)."""

from eval.audit_v4 import Unit, cluster, matching_copy


def _unit(match: str) -> Unit:
    return Unit(
        "d", "d", "dev", "notice", "bid_bond", "present", None, [], "", {}, "", match
    )


def test_matching_copy_drops_numbering_space_and_digits() -> None:
    assert matching_copy(["（３）　入札保証金　免除"]) == "入札保証金免除"
    assert matching_copy(["令和８年10月１日"]) == "令和#年#月#日"


def test_cluster_joins_near_duplicates_only() -> None:
    a = _unit(matching_copy(["入札保証金及び契約保証金免除。"]))
    b = _unit(matching_copy(["(2) 入札保証金及び契約保証金 免除"]))
    c = _unit(matching_copy(["契約保証金は、契約金額の100分の10以上を納付すること。"]))
    groups = sorted(cluster([a, b, c]), key=len)
    assert [len(g) for g in groups] == [1, 2]
    assert groups[0] == [c]
