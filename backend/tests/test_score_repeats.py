from dataclasses import dataclass

import pytest

from guitar_lab.analysis.score_repeats import unfold_measures


@dataclass
class Header:
    length: int = 960
    isRepeatOpen: bool = False
    repeatClose: int = -1
    repeatAlternative: int = 0


def test_unfolds_multi_measure_repeat_with_distinct_visits():
    visits = unfold_measures([Header(), Header(isRepeatOpen=True), Header(repeatClose=2), Header()])
    assert [v.measure for v in visits] == [1, 2, 3, 2, 3, 2, 3, 4]
    assert [v.occurrence for v in visits] == [1, 1, 1, 2, 2, 3, 3, 1]
    assert [v.playback_start_tick for v in visits] == list(range(0, 8 * 960, 960))


@pytest.mark.parametrize(
    "headers",
    [
        [Header(repeatAlternative=1)],
        [Header(repeatClose=1)],
        [Header(isRepeatOpen=True)],
        [Header(isRepeatOpen=True), Header(isRepeatOpen=True, repeatClose=1)],
    ],
)
def test_rejects_ambiguous_repeat_layouts(headers):
    with pytest.raises(ValueError):
        unfold_measures(headers)
