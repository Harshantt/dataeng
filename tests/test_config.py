from retail_lakehouse.config import PipelineConfig


def test_default_config_is_valid() -> None:
    config = PipelineConfig()
    assert config.customers > 0
    assert config.orders > 0
    assert config.channels
