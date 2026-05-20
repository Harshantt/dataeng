from retail_lakehouse.quality import CHECKS


def test_quality_checks_have_unique_names() -> None:
    names = [check.name for check in CHECKS]
    assert len(names) == len(set(names))
