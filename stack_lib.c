/*
 * stack_lib_c.c — реализация стека на чистом C для загрузки через ctypes.
 *
 * Компиляция:
 *   Linux/macOS:
 *     gcc -O2 -shared -fPIC -o stack_lib_c.so stack_lib_c.c
 *   Windows:
 *     gcc -O2 -shared -o stack_lib_c.dll stack_lib_c.c
 */

#include <stdlib.h>
#include <string.h>

/* ─────────────────────────────────────────────────────────────────
 *  Константы
 * ───────────────────────────────────────────────────────────────── */

#define MAX_STACKS    256   /* максимальное кол-во одновременных стеков */
#define INITIAL_CAP   16    /* начальная ёмкость стека                  */
#define INVALID_HDL   -1    /* маркер неверного дескриптора             */

/* ─────────────────────────────────────────────────────────────────
 *  Внутренняя структура стека
 * ───────────────────────────────────────────────────────────────── */

typedef struct {
    int  *data;     /* динамический массив элементов */
    int   size;     /* текущее количество элементов  */
    int   capacity; /* выделенная ёмкость            */
    int   in_use;   /* 1 — слот занят, 0 — свободен  */
} Stack;

/* глобальная таблица стеков */
static Stack g_stacks[MAX_STACKS];
static int   g_initialized = 0;

/* ─────────────────────────────────────────────────────────────────
 *  Внутренние вспомогательные функции
 * ───────────────────────────────────────────────────────────────── */

/* Инициализировать таблицу при первом вызове */
static void _init_table(void) {
    if (!g_initialized) {
        memset(g_stacks, 0, sizeof(g_stacks));
        g_initialized = 1;
    }
}

/* Проверить корректность дескриптора */
static int _valid(int handle) {
    return handle >= 0
        && handle < MAX_STACKS
        && g_stacks[handle].in_use;
}

/* Увеличить ёмкость массива вдвое */
static int _grow(Stack *s) {
    int   new_cap  = s->capacity * 2;
    int  *new_data = (int *)realloc(s->data, (size_t)new_cap * sizeof(int));
    if (!new_data) return 0;   /* нет памяти */
    s->data     = new_data;
    s->capacity = new_cap;
    return 1;
}

/* ─────────────────────────────────────────────────────────────────
 *  Экспортируемый C-интерфейс
 * ───────────────────────────────────────────────────────────────── */

#ifdef _WIN32
#  define EXPORT __declspec(dllexport)
#else
#  define EXPORT
#endif

/* ── Создать стек ────────────────────────────────────────────────
 * Возвращает дескриптор (>= 0) или INVALID_HDL при ошибке.        */
EXPORT int stack_c_new(void) {
    _init_table();

    for (int i = 0; i < MAX_STACKS; ++i) {
        if (!g_stacks[i].in_use) {
            int *buf = (int *)malloc(INITIAL_CAP * sizeof(int));
            if (!buf) return INVALID_HDL;

            g_stacks[i].data     = buf;
            g_stacks[i].size     = 0;
            g_stacks[i].capacity = INITIAL_CAP;
            g_stacks[i].in_use   = 1;
            return i;
        }
    }
    return INVALID_HDL;   /* таблица переполнена */
}

/* ── Добавить элемент ────────────────────────────────────────────
 * Возвращает 1 при успехе, 0 при ошибке.                          */
EXPORT int stack_c_push(int handle, int value) {
    if (!_valid(handle)) return 0;

    Stack *s = &g_stacks[handle];

    /* при необходимости расширяем буфер */
    if (s->size == s->capacity) {
        if (!_grow(s)) return 0;
    }

    s->data[s->size++] = value;
    return 1;
}

/* ── Удалить верхний элемент ─────────────────────────────────────
 * out_value — указатель для записи значения (может быть NULL).
 * Возвращает 1 при успехе, 0 если стек пуст или дескриптор неверен.*/
EXPORT int stack_c_pop(int handle, int *out_value) {
    if (!_valid(handle)) return 0;

    Stack *s = &g_stacks[handle];
    if (s->size == 0) return 0;

    int val = s->data[--s->size];
    if (out_value) *out_value = val;
    return 1;
}

/* ── Просмотреть верхний элемент ─────────────────────────────────
 * Не удаляет элемент.
 * Возвращает 1 при успехе, 0 если стек пуст или дескриптор неверен.*/
EXPORT int stack_c_peek(int handle, int *out_value) {
    if (!_valid(handle)) return 0;

    Stack *s = &g_stacks[handle];
    if (s->size == 0) return 0;

    if (out_value) *out_value = s->data[s->size - 1];
    return 1;
}

/* ── Проверить пустоту ───────────────────────────────────────────
 * Возвращает 1 если пуст (или дескриптор неверен), иначе 0.       */
EXPORT int stack_c_is_empty(int handle) {
    if (!_valid(handle)) return 1;
    return g_stacks[handle].size == 0 ? 1 : 0;
}

/* ── Количество элементов ────────────────────────────────────────*/
EXPORT int stack_c_size(int handle) {
    if (!_valid(handle)) return 0;
    return g_stacks[handle].size;
}

/* ── Скопировать элементы в буфер (сверху вниз) ─────────────────
 * buf      — внешний буфер для записи.
 * buf_size — размер буфера (макс. кол-во элементов).
 * Возвращает реальное кол-во записанных элементов.                 */
EXPORT int stack_c_get(int handle, int *buf, int buf_size) {
    if (!_valid(handle) || !buf || buf_size <= 0) return 0;

    Stack *s     = &g_stacks[handle];
    int    count = s->size < buf_size ? s->size : buf_size;

    /* копируем в обратном порядке: верхний элемент — первый */
    for (int i = 0; i < count; ++i)
        buf[i] = s->data[s->size - 1 - i];

    return count;
}

/* ── Очистить стек ───────────────────────────────────────────────
 * Не освобождает память буфера.
 * Возвращает 1 при успехе, 0 при неверном дескрипторе.            */
EXPORT int stack_c_clear(int handle) {
    if (!_valid(handle)) return 0;
    g_stacks[handle].size = 0;
    return 1;
}

/* ── Удалить стек и освободить память ────────────────────────────*/
EXPORT void stack_c_delete(int handle) {
    if (!_valid(handle)) return;
    free(g_stacks[handle].data);
    g_stacks[handle].data     = NULL;
    g_stacks[handle].size     = 0;
    g_stacks[handle].capacity = 0;
    g_stacks[handle].in_use   = 0;
}