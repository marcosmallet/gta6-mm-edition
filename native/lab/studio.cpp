#include "studio.hpp"

#include <utility>

namespace mm::study {

struct Studio::State {
    Snapshot visible = std::make_shared<const Pair>(Pair{Design::plain, Design::plain});
    bool busy = false;

    // A duração da guarda cobre os dois callbacks e a validação entre eles.
    class Scope final {
    public:
        explicit Scope(State& state) noexcept : state_(state), previous_(state.visible) {
            state_.busy = true;
        }

        Scope(const Scope&) = delete;
        Scope& operator=(const Scope&) = delete;

        ~Scope() noexcept {
            state_.visible = std::move(previous_);
            state_.busy = false;
        }

    private:
        State& state_;
        Snapshot previous_;
    };
};

Studio::Studio() : state_(std::make_shared<State>()) {}

Snapshot Studio::current() const noexcept {
    return state_->visible;
}

Result Studio::preview(const Provider& provider, const Observer& observe) {
    // Esta referência mantém o estado vivo até a destruição da guarda.
    const auto state = state_;
    if (state->busy) return Result::busy;
    if (!provider || !observe) return Result::rejected;

    State::Scope scope(*state);
    const Pair candidate{provider(Shirt::white), provider(Shirt::navy)};
    const bool known = candidate.white == Design::plain || candidate.white == Design::test;
    if (!known || candidate.navy != Design::plain) return Result::rejected;

    state->visible = std::make_shared<const Pair>(candidate);
    observe(state->visible);
    return Result::accepted;
}

}  // namespace mm::study
