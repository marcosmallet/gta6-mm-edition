#include "studio.hpp"

#include <iostream>
#include <stdexcept>
#include <utility>

namespace {
using namespace mm::study;

Design test_print(Shirt shirt) {
    return shirt == Shirt::white ? Design::test : Design::plain;
}

void show(const char* phase, const Snapshot& pair) {
    const auto label = [](Design d) { return d == Design::test ? "M&M TEST 001" : "lisa"; };
    std::cout << phase << " | branca " << label(pair->white)
              << " | azul " << label(pair->navy) << '\n';
}

void require(bool condition) {
    if (!condition) throw std::logic_error("Resultado inesperado no laboratório.");
}

void study() {
    Studio studio;
    const auto original = studio.current();
    Snapshot saved;
    std::weak_ptr<const Pair> witness;
    show("Antes", original);

    const auto result = studio.preview(test_print, [&](Snapshot pair) {
        require(studio.current() == pair);
        show("Durante", pair);
        witness = pair;
        saved = std::move(pair);
    });
    require(result == Result::accepted && studio.current() == original);
    show("Depois", studio.current());

    // O objeto publicado sobrevive enquanto houver uma referência forte.
    require(!witness.expired() && saved && saved->white == Design::test);
    show("Leitura guardada", saved);
    saved.reset();
    require(witness.expired());
    std::cout << "Última referência forte liberada. O objeto temporário expirou.\n";

    const auto invalid = [](Shirt) { return Design::test; };
    const auto denied = studio.preview(invalid, [](Snapshot) {
        throw std::logic_error("A dupla inválida chegou ao observador.");
    });
    require(denied == Result::rejected && studio.current() == original);
    std::cout << "Alteração da peça azul recusada antes da publicação.\n";

    bool caught = false;
    try {
        const auto failed = studio.preview(test_print, [](Snapshot) {
            throw std::runtime_error("Falha simulada no observador.");
        });
        (void)failed;
    } catch (const std::runtime_error& error) {
        caught = true;
        std::cout << error.what() << '\n';
    }
    require(caught && studio.current() == original);
    show("Após a exceção", studio.current());
}
}  // namespace

int main() {
    try {
        study();
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
