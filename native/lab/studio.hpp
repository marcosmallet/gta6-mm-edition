#pragma once

#include <functional>
#include <memory>

namespace mm::study {

enum class Shirt { white, navy };
enum class Design { plain, test };
enum class Result { accepted, rejected, busy };

struct Pair {
    Design white;
    Design navy;
};

// Um leitor pode reter a dupla sem alterar seu conteúdo.
using Snapshot = std::shared_ptr<const Pair>;
using Provider = std::function<Design(Shirt)>;
using Observer = std::function<void(Snapshot)>;

// Uma instância por fluxo de execução. Chamadas síncronas, sem concorrência.
class Studio final {
public:
    Studio();
    Studio(const Studio&) = delete;
    Studio& operator=(const Studio&) = delete;
    Studio(Studio&&) = delete;
    Studio& operator=(Studio&&) = delete;

    [[nodiscard]] Snapshot current() const noexcept;

    // Os callbacks só são consultados durante a chamada.
    // A leitura original volta a ser a atual mesmo se algum deles lançar exceção.
    [[nodiscard]] Result preview(const Provider& provider, const Observer& observe);

private:
    struct State;
    std::shared_ptr<State> state_;
};

}  // namespace mm::study
