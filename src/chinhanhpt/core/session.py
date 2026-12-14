"""Phiên chỉnh sửa: trạng thái hiện tại, xoay/lật/cắt và lịch sử hoàn tác.

Trạng thái lưu ảnh nền (sau các thao tác hình học) cùng thông số màu và bộ lọc,
nên kéo thanh trượt không làm mất chất lượng ảnh gốc.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from PIL import Image

from chinhanhpt.core.adjust import FILTERS, NEUTRAL, Adjustments, apply_edits

HISTORY_LIMIT = 50


@dataclass(frozen=True, eq=False)
class EditState:
    base: Image.Image
    adjustments: Adjustments = NEUTRAL
    filter_id: str = "none"

    @property
    def size(self) -> tuple[int, int]:
        return self.base.size

    def same_as(self, other: "EditState") -> bool:
        # So sánh ảnh theo đối tượng, không theo từng điểm ảnh, để nhanh.
        return (
            self.base is other.base
            and self.adjustments == other.adjustments
            and self.filter_id == other.filter_id
        )


class EditSession:
    def __init__(self, original: Image.Image) -> None:
        self.original = original
        self._history: list[EditState] = [EditState(original)]
        self._index = 0

    # ---- trạng thái ----

    @property
    def state(self) -> EditState:
        return self._history[self._index]

    @property
    def can_undo(self) -> bool:
        return self._index > 0

    @property
    def can_redo(self) -> bool:
        return self._index < len(self._history) - 1

    @property
    def is_modified(self) -> bool:
        s = self.state
        return s.base is not self.original or not s.adjustments.is_neutral() or s.filter_id != "none"

    def push(self, state: EditState) -> None:
        if state.same_as(self.state):
            return
        del self._history[self._index + 1 :]
        self._history.append(state)
        if len(self._history) > HISTORY_LIMIT:
            del self._history[0]
        self._index = len(self._history) - 1

    def undo(self) -> bool:
        if not self.can_undo:
            return False
        self._index -= 1
        return True

    def redo(self) -> bool:
        if not self.can_redo:
            return False
        self._index += 1
        return True

    # ---- thao tác ----

    def set_adjustment(self, name: str, value: int) -> None:
        self.push(replace(self.state, adjustments=self.state.adjustments.with_value(name, value)))

    def set_adjustments(self, adjustments: Adjustments) -> None:
        self.push(replace(self.state, adjustments=adjustments))

    def set_filter(self, filter_id: str) -> None:
        if filter_id not in FILTERS:
            raise KeyError(filter_id)
        self.push(replace(self.state, filter_id=filter_id))

    def rotate(self, degrees: int) -> None:
        """Xoay theo chiều kim đồng hồ, bội số của 90 độ."""
        turns = (degrees // 90) % 4
        if turns == 0:
            return
        method = {1: Image.Transpose.ROTATE_270, 2: Image.Transpose.ROTATE_180, 3: Image.Transpose.ROTATE_90}[turns]
        self.push(replace(self.state, base=self.state.base.transpose(method)))

    def flip(self, horizontal: bool) -> None:
        method = Image.Transpose.FLIP_LEFT_RIGHT if horizontal else Image.Transpose.FLIP_TOP_BOTTOM
        self.push(replace(self.state, base=self.state.base.transpose(method)))

    def crop(self, x: float, y: float, w: float, h: float) -> bool:
        """Cắt theo khung tỉ lệ 0..1 trên ảnh hiện tại. Trả False nếu khung không hợp lệ."""
        width, height = self.state.size
        left = round(max(0.0, min(1.0, x)) * width)
        top = round(max(0.0, min(1.0, y)) * height)
        right = round(max(0.0, min(1.0, x + w)) * width)
        bottom = round(max(0.0, min(1.0, y + h)) * height)
        if right - left < 1 or bottom - top < 1:
            return False
        if (left, top, right, bottom) == (0, 0, width, height):
            return False
        self.push(replace(self.state, base=self.state.base.crop((left, top, right, bottom))))
        return True

    def reset(self) -> None:
        self.push(EditState(self.original))

    # ---- kết xuất ----

    def render(self, state: EditState | None = None) -> Image.Image:
        state = state or self.state
        return apply_edits(state.base, state.adjustments, state.filter_id)
