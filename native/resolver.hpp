#pragma once

#include <cstddef>
#include <cstdint>
#include <optional>
#include <string_view>

// Somente memória emprestada. O host autentica os três buffers antes de
// construir o resolvedor e os mantém vivos e imutáveis durante todo o uso.
namespace mm {
struct Bytes {
    const std::uint8_t* data;
    std::size_t size;
};

struct Query {
    std::string_view title, version, path;
    std::uint32_t index;
    std::string_view texture, item;
};

inline constexpr std::string_view path = "data/ttdb/peds/decorations_3_3.ttpf";
inline constexpr Query white{"PPSA38500", "01.002.002", path, 1019, "9AD9A9CD2697B2E7", "4215264C"};
inline constexpr Query navy{"PPSA38500", "01.002.002", path, 674, "670891C1CAFD29E3", "34428AA7"};

constexpr bool operator==(const Query& a, const Query& b) noexcept {
    return a.title == b.title && a.version == b.version && a.path == b.path &&
           a.index == b.index && a.texture == b.texture && a.item == b.item;
}

enum class Phase : unsigned char { before, active, after };
inline constexpr std::size_t header_size = 148;
inline constexpr std::size_t levels = 9;

namespace detail {
constexpr std::size_t length(std::size_t level) noexcept {
    // Os nove níveis têm lados múltiplos de quatro. Cada bloco 4x4 ocupa 16 bytes.
    const std::size_t blocks = 256u >> level;
    return blocks * blocks * 16;
}

constexpr std::size_t start(std::size_t level) noexcept {
    std::size_t pos = header_size;
    for (std::size_t i = 0; i < level; ++i) pos += length(i);
    return pos;
}

inline bool valid(Bytes dds) noexcept {
    if (!dds.data || dds.size != start(levels)) return false;
    // Leitura little-endian sem suposições sobre alinhamento ou CPU.
    auto word = [dds](std::size_t at) {
        const auto* p = dds.data + at;
        return std::uint32_t(p[0]) | (std::uint32_t(p[1]) << 8) |
               (std::uint32_t(p[2]) << 16) | (std::uint32_t(p[3]) << 24);
    };
    return word(0) == 0x20534444 && word(4) == 124 &&  // DDS
           word(12) == 1024 && word(16) == 1024 && word(24) <= 1 &&
           word(28) == levels && word(76) == 32 && (word(80) & 4) != 0 &&
           word(84) == 0x30315844 && word(112) == 0 && // DX10, sem cubo ou volume
           word(128) == 99 && word(132) == 3 && word(136) == 0 &&
           word(140) == 1 && word(144) <= 4; // BC7 sRGB, 2D, uma única imagem
}
} // namespace detail

inline constexpr std::size_t dds_size = detail::start(levels);
static_assert(dds_size == 1398244);

class Resolver {
public:
    static std::optional<Resolver> create(Bytes original, Bytes control, Bytes test) noexcept {
        if (!detail::valid(original) || !detail::valid(control) || !detail::valid(test))
            return std::nullopt;
        return Resolver(original, control, test);
    }

    // Recusa = nenhuma substituição. Cabe ao host manter seu fluxo normal.
    [[nodiscard]] std::optional<Bytes> resolve(const Query& q, Phase phase,
                                               std::size_t level) const noexcept {
        if (level >= levels) return std::nullopt;
        if (phase != Phase::before && phase != Phase::active && phase != Phase::after)
            return std::nullopt;
        const std::uint8_t* base;
        if (q == white) base = phase == Phase::active ? test_ : original_;
        else if (q == navy) base = control_;
        else return std::nullopt;
        return Bytes{base + detail::start(level), detail::length(level)};
    }

private:
    Resolver(Bytes original, Bytes control, Bytes test) noexcept
        : original_(original.data), control_(control.data), test_(test.data) {}
    const std::uint8_t *original_, *control_, *test_;
};
} // namespace mm
