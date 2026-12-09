
"""Configuration for cricket match formats."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FormatConfig:
    key: str
    balls_per_over: int
    max_overs: int
    recent_window_overs: int

    @property
    def max_balls(self) -> int:
        return self.balls_per_over * self.max_overs

    def phase_for_over(self, over: int) -> str:
        if over <= 10:
            return "Powerplay"
        elif over <= 40:
            return "Middle"
        return "Death"


FORMATS = {
    "ODI": FormatConfig(
        key="ODI",
        balls_per_over=6,
        max_overs=50,
        recent_window_overs=10,
    )
}


def get_format(format_key: str) -> FormatConfig:
    key = format_key.upper()

    if key not in FORMATS:
        raise ValueError(f"Unsupported cricket format: {format_key}")

    return FORMATS[key]
