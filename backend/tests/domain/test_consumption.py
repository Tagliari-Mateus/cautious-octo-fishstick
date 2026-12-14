import pytest

from app.domain.consumption import analyze_consumption, is_billed_at_minimum
from app.domain.entities import ConnectionType
from app.domain.errors import InsufficientConsumptionDataError, InvalidInputError


def test_case_study_average_excludes_minimum_months(case_consumption, case_connection):
    analysis = analyze_consumption(case_consumption, case_connection)

    assert analysis.availability_cost_kwh == 50
    assert analysis.excluded_month_indexes == (0, 2, 4, 6, 8, 10)
    assert analysis.considered_months == 6
    assert analysis.average_consumption_kwh == pytest.approx(265.83, abs=0.01)
    assert analysis.billable_consumption_kwh == pytest.approx(215.83, abs=0.01)


def test_case_study_twelve_month_average_would_be_distorted(case_consumption):
    """Sanidade do TCC: sem a exclusão (RF03) a média cairia para 157,92 kWh."""
    assert sum(case_consumption) / 12 == pytest.approx(157.92, abs=0.01)


def test_steps_are_traceable(case_consumption, case_connection):
    analysis = analyze_consumption(case_consumption, case_connection)
    codes = [s.code for s in analysis.steps]
    assert codes == ["average_consumption", "billable_consumption"]
    assert analysis.steps[1].substitution == "265,83 − 50"
    assert analysis.steps[1].reference.startswith("Eq. 1")


@pytest.mark.parametrize(
    ("connection", "expected"),
    [
        (ConnectionType.SINGLE_PHASE, 30),
        (ConnectionType.TWO_PHASE_TWO_WIRES, 30),
        (ConnectionType.TWO_PHASE_THREE_WIRES, 50),
        (ConnectionType.THREE_PHASE, 100),
    ],
)
def test_availability_cost_follows_ren_1000(connection, expected):
    assert connection.availability_cost_kwh == expected


def test_month_equal_to_availability_cost_is_excluded():
    assert is_billed_at_minimum(100, 100)
    assert not is_billed_at_minimum(100.1, 100)


def test_all_months_at_minimum_raises():
    with pytest.raises(InsufficientConsumptionDataError):
        analyze_consumption([30] * 12, ConnectionType.SINGLE_PHASE)


def test_negative_or_empty_input_raises():
    with pytest.raises(InvalidInputError):
        analyze_consumption([], ConnectionType.SINGLE_PHASE)
    with pytest.raises(InvalidInputError):
        analyze_consumption([100, -1], ConnectionType.SINGLE_PHASE)
