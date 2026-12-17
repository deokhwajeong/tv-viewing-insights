import pytest

from tv_viewing_insights.generate import generate
from tv_viewing_insights.pipeline import analyze
from tv_viewing_insights.quality import run_gate


@pytest.fixture(scope="session")
def data():
    return generate(seed=11, devices=4000)


@pytest.fixture(scope="session")
def gate(data):
    return run_gate(data.sessions)


@pytest.fixture(scope="session")
def result(data):
    return analyze(data)
