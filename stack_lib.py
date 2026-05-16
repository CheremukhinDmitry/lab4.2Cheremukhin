"""
stack_lib.py — Python-реализация стека, совместимая с ctypes-интерфейсом.
"""

# ─────────────────────────────────────────────────────────────────
#  Внутреннее хранилище
# ─────────────────────────────────────────────────────────────────

_stacks: dict[int, list[int]] = {}
_next_handle: int = 1


def _new_stack() -> int:
    global _next_handle
    handle = _next_handle
    _stacks[handle] = []
    _next_handle += 1
    return handle


def _push(handle: int, value: int) -> bool:
    if handle not in _stacks:
        return False
    _stacks[handle].append(value)
    return True


def _pop(handle: int) -> tuple[bool, int]:
    if handle not in _stacks or not _stacks[handle]:
        return False, 0
    return True, _stacks[handle].pop()


def _peek(handle: int) -> tuple[bool, int]:
    if handle not in _stacks or not _stacks[handle]:
        return False, 0
    return True, _stacks[handle][-1]


def _is_empty(handle: int) -> bool:
    return handle not in _stacks or len(_stacks[handle]) == 0


def _size(handle: int) -> int:
    if handle not in _stacks:
        return 0
    return len(_stacks[handle])


def _get_items(handle: int) -> list[int]:
    if handle not in _stacks:
        return []
    return list(reversed(_stacks[handle]))


def _clear(handle: int) -> bool:
    if handle not in _stacks:
        return False
    _stacks[handle].clear()
    return True


def _delete_stack(handle: int) -> None:
    _stacks.pop(handle, None)


# ─────────────────────────────────────────────────────────────────
#  Публичный ctypes-совместимый интерфейс
# ─────────────────────────────────────────────────────────────────

class PyStackLib:
    """Обёртка Python-реализации под интерфейс ctypes."""

    class _Func:
        """Имитирует ctypes-функцию."""
        def __init__(self, fn):
            self._fn      = fn
            self.restype  = None
            self.argtypes = None

        def __call__(self, *args):
            return self._fn(*args)

    def __init__(self):
        self.stack_new      = self._Func(_new_stack)
        self.stack_push     = self._Func(self._push_wrap)
        self.stack_pop      = self._Func(self._pop_wrap)
        self.stack_peek     = self._Func(self._peek_wrap)
        self.stack_is_empty = self._Func(lambda h: int(_is_empty(h)))
        self.stack_size     = self._Func(_size)
        self.stack_get      = self._Func(self._get_wrap)
        self.stack_clear    = self._Func(lambda h: int(_clear(h)))
        self.stack_delete   = self._Func(_delete_stack)

    @staticmethod
    def _push_wrap(handle: int, value: int) -> int:
        return int(_push(handle, value))

    @staticmethod
    def _pop_wrap(handle: int, out_value) -> int:
        ok, val = _pop(handle)
        if ok and out_value is not None:
            out_value[0] = val
        return int(ok)

    @staticmethod
    def _peek_wrap(handle: int, out_value) -> int:
        ok, val = _peek(handle)
        if ok and out_value is not None:
            out_value[0] = val
        return int(ok)

    @staticmethod
    def _get_wrap(handle: int, buf, buf_size: int) -> int:
        items = _get_items(handle)
        count = min(len(items), buf_size)
        for i in range(count):
            buf[i] = items[i]
        return count