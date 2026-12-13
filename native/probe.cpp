#include "resolver.hpp"

#include <array>
#include <iostream>
#include <limits>
#include <vector>

namespace {
using namespace mm;
constexpr std::array phases{Phase::before, Phase::active, Phase::after};
constexpr std::array keys{white, navy};

Bytes view(const std::vector<std::uint8_t>& data) {
    return {data.data(), data.size()};
}

// Não usar assert aqui: os testes também devem executar com NDEBUG.
bool self_test(const Resolver& resolver, Bytes a, Bytes b, Bytes c) {
    for (const Phase phase : phases) {
        for (const Query& key : keys) {
            const auto reject = [&](Query q) { return !resolver.resolve(q, phase, 0); };
            Query q = key;
            q.title = "PPSA38501";
            if (!reject(q)) return false;
            q = key;
            q.version = "01.002.001";
            if (!reject(q)) return false;
            q.version = "1.2.2";
            if (!reject(q)) return false;
            q = key;
            q.path = "data/ttdb/peds/./decorations_3_3.ttpf";
            if (!reject(q)) return false;
            const auto& other = key == white ? navy : white;
            q = key;
            q.index = other.index;
            if (!reject(q)) return false;
            q = key;
            q.texture = other.texture;
            if (!reject(q)) return false;
            q = key;
            q.item = other.item;
            if (!reject(q)) return false;
            if (resolver.resolve(key, phase, 9) ||
                resolver.resolve(key, phase, std::numeric_limits<std::size_t>::max()) ||
                resolver.resolve(key, static_cast<Phase>(255), 0)) return false;

            const Bytes expected = key == navy ? b : (phase == Phase::active ? c : a);
            std::size_t pos = 148;
            std::size_t side = 1024;
            for (std::size_t i = 0; i < levels; ++i, side /= 2) {
                auto part = resolver.resolve(key, phase, i);
                if (!part || part->data != expected.data + pos || part->size != side * side)
                    return false;
                pos += part->size;
            }
            if (pos != expected.size) return false;
        }
    }
    if (Resolver::create({nullptr,a.size}, b, c) ||
        Resolver::create(a, {b.data,b.size-1}, c) ||
        Resolver::create(a, b, {c.data,c.size+1})) return false;
    std::vector<std::uint8_t> bad(a.data, a.data + a.size);
    for (auto pos : {0,4,12,16,24,28,76,80,84,112,128,132,136,140,144}) {
        bad[pos] ^= pos == 80 ? 4 : 128;
        if (Resolver::create(view(bad),b,c) || Resolver::create(a,view(bad),c) ||
            Resolver::create(a,b,view(bad))) return false;
        bad[pos] = a.data[pos];
    }
    return true;
}
} // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::array<std::vector<std::uint8_t>,3> data;
    for (auto& dds : data) {
        dds.resize(mm::dds_size);
        if (!std::cin.read(reinterpret_cast<char*>(dds.data()), dds.size())) return 2;
    }
    if (std::cin.peek() != std::char_traits<char>::eof() || std::cin.bad()) return 2;
    const auto a = view(data[0]), b = view(data[1]), c = view(data[2]);
    const auto resolver = mm::Resolver::create(a,b,c);
    if (!resolver) return 3;
    if (!self_test(*resolver,a,b,c)) return 4;
    for (auto phase : phases) {
        for (const auto& key : keys) {
            for (std::size_t i = 0; i < mm::levels; ++i) {
                const auto section = resolver->resolve(key, phase, i);
                if (!section) return 4;
                if (!std::cout.write(reinterpret_cast<const char*>(section->data), section->size))
                    return 5;
            }
        }
    }
    return std::cout.flush() ? 0 : 5;
}
