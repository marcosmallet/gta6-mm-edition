#include "studio.hpp"

#include <initializer_list>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <type_traits>
#include <utility>

namespace {
using namespace mm::study;

static_assert(!std::is_copy_constructible_v<Studio> && !std::is_copy_assignable_v<Studio>);
static_assert(!std::is_move_constructible_v<Studio> && !std::is_move_assignable_v<Studio>);
static_assert(std::is_same_v<Snapshot, std::shared_ptr<const Pair>>);
static_assert(std::is_same_v<decltype(std::declval<const Studio&>().current()), Snapshot>);
static_assert(noexcept(std::declval<const Studio&>().current()));

void check(bool ok, const char* reason) {
    if (!ok) throw std::runtime_error(reason);
}

bool identical(const Snapshot& a, const Snapshot& b) {
    return a == b && !a.owner_before(b) && !b.owner_before(a);
}

void designs(const Snapshot& pair, Design white) {
    check(pair && pair->white == white && pair->navy == Design::plain,
          "Par de camisetas divergente");
}

Provider provide(Design white, Design navy = Design::plain) {
    return [=](Shirt shirt) {
        check(shirt == Shirt::white || shirt == Shirt::navy, "Peça desconhecida");
        return shirt == Shirt::white ? white : navy;
    };
}

struct Session {
    Studio studio;
    const Snapshot original = studio.current();

    Session() { restored(); }

    void restored() const {
        designs(original, Design::plain);
        check(identical(original, studio.current()), "A identidade original mudou");
    }

    void accept(Design white) {
        int visits = 0;
        std::weak_ptr<const Pair> temporary;
        const auto result = studio.preview(provide(white), [&](Snapshot pair) {
            ++visits;
            temporary = pair;
            designs(original, Design::plain);
            designs(pair, white);
            check(identical(pair, studio.current()), "A prévia observada não está ativa");
        });
        check(result == Result::accepted && visits == 1, "Prévia válida não observada uma vez");
        if (white == Design::test) check(temporary.expired(), "Prévia retida após o retorno");
        restored();
    }

    void reject(const Provider& provider) {
        bool observed = false;
        const auto result = studio.preview(provider, [&](Snapshot) { observed = true; });
        check(result == Result::rejected && !observed, "Prévia inválida publicada");
        restored();
        accept(Design::test);
    }
};

struct Failure {
    int marker;
};

void throwing_provider(Shirt target) {
    Session s;
    bool observed = false;
    bool propagated = false;
    try {
        (void)s.studio.preview([&](Shirt shirt) {
            s.restored();
            if (shirt == target) throw Failure{73};
            return shirt == Shirt::white ? Design::test : Design::plain;
        }, [&](Snapshot) { observed = true; });
    } catch (const Failure& error) {
        s.restored();
        propagated = error.marker == 73;
    }
    check(propagated && !observed, "Falha do provedor ocultada ou prévia publicada");
    s.accept(Design::test);
}

void throwing_observer() {
    Session s;
    std::weak_ptr<const Pair> temporary;
    bool propagated = false;
    try {
        (void)s.studio.preview(provide(Design::test), [&](Snapshot pair) {
            designs(pair, Design::test);
            temporary = pair;
            throw Failure{91};
        });
    } catch (const Failure& error) {
        s.restored();
        propagated = error.marker == 91;
    }
    check(propagated && temporary.expired(), "Falha do observador ocultada ou prévia retida");
    s.accept(Design::test);
}

void reentry() {
    Session s;
    auto busy = [&] {
        const auto before = s.studio.current();
        bool called = false;
        const auto result = s.studio.preview(
            [&](Shirt) { called = true; return Design::plain; },
            [&](Snapshot) { called = true; });
        check(result == Result::busy && !called, "Uma chamada interna iniciou outra prévia");
        check(identical(before, s.studio.current()), "Reentrada alterou a sessão externa");
    };
    bool white = false, navy = false, observed = false;
    const auto result = s.studio.preview([&](Shirt shirt) {
        s.restored();
        busy();
        if (shirt == Shirt::white) white = true;
        if (shirt == Shirt::navy) navy = true;
        return shirt == Shirt::white ? Design::test : Design::plain;
    }, [&](Snapshot pair) {
        observed = true;
        designs(pair, Design::test);
        busy();
        busy();  // Uma recusa anterior não deve liberar a sessão externa.
    });
    check(result == Result::accepted && white && navy && observed, "Ciclo externo incompleto");
    s.restored();
    s.accept(Design::plain);
}

void retained_snapshot() {
    Session s;
    Snapshot retained;
    const auto result = s.studio.preview(provide(Design::test), [&](Snapshot pair) {
        retained = pair;
    });
    check(result == Result::accepted, "Prévia recusada");
    s.restored();
    std::weak_ptr<const Pair> lifetime = retained;
    s.accept(Design::plain);
    designs(retained, Design::test);
    retained.reset();
    check(lifetime.expired(), "O Studio reteve a prévia após o último leitor");
    s.restored();
}

void reader_outlives_studio() {
    Snapshot retained;
    std::weak_ptr<const Pair> initial;
    std::weak_ptr<const Pair> preview;
    {
        Studio studio;
        initial = studio.current();
        const auto result = studio.preview(provide(Design::test), [&](Snapshot pair) {
            retained = pair;
            preview = pair;
        });
        check(result == Result::accepted && !initial.expired(), "Sessão interrompida");
    }
    check(initial.expired(), "A leitura manteve o estado inteiro em vida");
    designs(retained, Design::test);
    retained.reset();
    check(preview.expired(), "A leitura sobreviveu ao último leitor");
}

void callback_lifetime() {
    Session s;
    for (const auto navy : {Design::plain, Design::test}) {
        auto token = std::make_shared<int>(0);
        std::weak_ptr<int> lifetime = token;
        const auto result = s.studio.preview([token, navy](Shirt shirt) {
            ++*token;
            return shirt == Shirt::white ? Design::test : navy;
        }, [token](Snapshot) { ++*token; });
        check(result == (navy == Design::plain ? Result::accepted : Result::rejected),
              "Resultado inesperado ao verificar a duração das funções");
        token.reset();
        check(lifetime.expired(), "O Studio reteve uma função após o retorno");
        s.restored();
    }
}

void missing_observer() {
    Session s;
    check(s.studio.preview(provide(Design::test), Observer{}) == Result::rejected,
          "Observador vazio aceito");
    s.restored();
    s.accept(Design::test);
}

struct Test {
    const char* name;
    void (*run)();
};

constexpr auto invalid = static_cast<Design>(17);
const Test tests[] = {
    {"par inicial e prévia lisa", [] { Session{}.accept(Design::plain); }},
    {"estampa somente na branca", [] { Session{}.accept(Design::test); }},
    {"estampa indevida na azul", [] { Session{}.reject(provide(Design::test, Design::test)); }},
    {"valor inválido na branca", [] { Session{}.reject(provide(invalid)); }},
    {"valor inválido na azul", [] { Session{}.reject(provide(Design::plain, invalid)); }},
    {"provedor vazio", [] { Session{}.reject(Provider{}); }},
    {"observador vazio", missing_observer},
    {"exceção ao consultar a branca", [] { throwing_provider(Shirt::white); }},
    {"exceção ao consultar a azul", [] { throwing_provider(Shirt::navy); }},
    {"exceção do observador", throwing_observer},
    {"reentrada no provedor e no observador", reentry},
    {"referência retida pelo leitor", retained_snapshot},
    {"leitor sobrevive à sessão", reader_outlives_studio},
    {"liberação das funções", callback_lifetime},
    {"ciclos alternados", [] {
        Session s;
        for (int i = 0; i < 100; ++i) s.accept(i % 2 ? Design::plain : Design::test);
    }},
};
}  // namespace

int main() {
    int total = 0, passed = 0;
    for (const auto& test : tests) {
        ++total;
        try {
            test.run();
            ++passed;
        } catch (const std::exception& error) {
            std::cerr << "Falha em " << test.name << " — " << error.what() << '\n';
        } catch (...) {
            std::cerr << "Exceção inesperada em " << test.name << '\n';
        }
    }
    std::cout << passed << " de " << total << " testes aprovados.\n";
    return passed == total ? 0 : 1;
}
