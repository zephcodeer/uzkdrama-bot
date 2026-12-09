from scripts.autopilot_audit import AuditCollector, build_report


def test_report_splits_new_and_missing_and_picks_best_quality():
    c = AuditCollector()
    c.add(-1, "A", 10, "Yuz kunlik yolgon", [1, 2], "720p")
    c.add(-2, "B", 20, "Yuz kunlik yolğon", [2, 3], "1080p")
    c.add(-1, "A", 11, "Yangi Dorama", [1], "720p")
    c.add(-1, "A", 12, "Orfan Dorama", [5], "720p")
    known = {"100 kunlik yolgon": (7, {1, 2})}
    report = build_report(c.entries(), known)
    assert report["summary"] == {
        "new_doramas": 2, "new_doramas_from_ep1": 1,
        "doramas_with_missing_eps": 1, "missing_eps_total": 1,
    }
    assert [r["title"] for r in report["new"]] == ["Yangi Dorama", "Orfan Dorama"]
    assert report["missing"][0]["missing_episodes"] == [3]
    assert report["missing"][0]["sources"]["2"] == [-2, 20]  # 1080p manba tanlangan


def test_classify_applies_live_filters():
    from types import SimpleNamespace
    from unittest.mock import patch

    from scripts import autopilot_donor_listener as ap

    def msg(text):
        return SimpleNamespace(id=1, text=text, message=text)

    with patch.object(ap, "get_video_attributes", return_value=(True, 1800, 1920, 1080, 10)):
        ok = ap.classify_for_audit(msg("Sirli dunyo 3-qism o'zbek tilida"), "Ch", "ch", -5)
        assert ok and ok[0].lower() == "sirli dunyo" and ok[1] == [3]
        assert ap.classify_for_audit(msg("Sirli dunyo 3-qism o'zbek subtitr"), "Ch", "ch", -5) is None
        assert ap.classify_for_audit(msg("Sirli dunyo 3-qism"), "Ch", "ch", -5) is None
    with patch.object(ap, "get_video_attributes", return_value=(False, 0, 0, 0, 0)):
        assert ap.classify_for_audit(msg("x 1-qism o'zbek tilida"), "Ch", "ch", -5) is None
