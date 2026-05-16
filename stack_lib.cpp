/*
 * stack_lib.cpp — C++ реализация стека для загрузки через ctypes.
 *
 * Компиляция:
 *   Linux/macOS:
 *     g++ -O2 -shared -fPIC -o stack_lib_cpp.so stack_lib.cpp
 *   Windows:
 *     g++ -O2 -shared -o stack_lib_cpp.dll stack_lib.cpp
 */

#include <cstdint>
#include <unordered_map>
#include <vector>
#include <algorithm>

static std::unordered_map<int, std::vector<int>> g_stacks;
static int g_next_handle = 1;

extern "C" {

int stack_cpp_new() {
    int handle = g_next_handle++;
    g_stacks[handle] = std::vector<int>();
    return handle;
}

int stack_cpp_push(int handle, int value) {
    auto it = g_stacks.find(handle);
    if (it == g_stacks.end()) return 0;
    it->second.push_back(value);
    return 1;
}

int stack_cpp_pop(int handle, int* out_value) {
    auto it = g_stacks.find(handle);
    if (it == g_stacks.end() || it->second.empty()) return 0;
    if (out_value) *out_value = it->second.back();
    it->second.pop_back();
    return 1;
}

int stack_cpp_peek(int handle, int* out_value) {
    auto it = g_stacks.find(handle);
    if (it == g_stacks.end() || it->second.empty()) return 0;
    if (out_value) *out_value = it->second.back();
    return 1;
}

int stack_cpp_is_empty(int handle) {
    auto it = g_stacks.find(handle);
    if (it == g_stacks.end()) return 1;
    return it->second.empty() ? 1 : 0;
}

int stack_cpp_size(int handle) {
    auto it = g_stacks.find(handle);
    if (it == g_stacks.end()) return 0;
    return static_cast<int>(it->second.size());
}

int stack_cpp_get(int handle, int* buf, int buf_size) {
    auto it = g_stacks.find(handle);
    if (it == g_stacks.end() || !buf || buf_size <= 0) return 0;
    const auto& vec   = it->second;
    int         count = std::min(buf_size, (int)vec.size());
    for (int i = 0; i < count; ++i)
        buf[i] = vec[(int)vec.size() - 1 - i];
    return count;
}

int stack_cpp_clear(int handle) {
    auto it = g_stacks.find(handle);
    if (it == g_stacks.end()) return 0;
    it->second.clear();
    return 1;
}

void stack_cpp_delete(int handle) {
    g_stacks.erase(handle);
}

} // extern "C"