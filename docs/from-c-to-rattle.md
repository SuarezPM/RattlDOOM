# From C to Rattle, one function

This guide takes one function of Doom from C to [Rattle](https://github.com/anthropics/rattle), a language that builds a program only together with its proofs. The function decides whether a locked door opens. It is short, and it shows what we learned while porting the whole game: **getting a proof is the easy part, and asking for the right one is the work.**

You should know C and have seen some Rust. You don't need to know anything about proofs. Every version below was built with Rattle at `3237c1496`; [the end](#run-it-yourself) says how to repeat that.

## The C

```c
switch (line->special)
{
  case 99:  // Blue Lock
  case 133:
    if (!p->cards[it_bluecard] && !p->cards[it_blueskull])
        return 0;
    break;

  case 134: // Red Lock
  case 135:
    if (!p->cards[it_redcard] && !p->cards[it_redskull])
        return 0;
    break;

  case 136: // Yellow Lock
  case 137:
    if (!p->cards[it_yellowcard] && !p->cards[it_yellowskull])
        return 0;
    break;
}

return EV_DoDoor(line);
```

This is `EV_DoLockedDoor` without its messages, its sounds and the test that it was a player who used the line. To keep the example small, a door here is just a number in a list of doors that have started to open. The real `EV_DoDoor` looks for every sector with the line's tag.

## 1. Write it down as it is

Pointers become indices, and globals become fields of a struct that the function gets as `&mut`:

```rattle
#[derive(Drop)]
pub struct Game {
    pub cards: [bool; 6],
    pub lines: Vec<Line>,
    pub doors: Vec<u16>,
}
```

```rattle
#[total]
pub fn use_line(game: &mut Game, line: usize) -> bool
{
    let l = game.lines[line];
    let ok = match l.special {
        99 | 133 => game.cards[0] || game.cards[3],
        134 | 135 => game.cards[2] || game.cards[5],
        136 | 137 => game.cards[1] || game.cards[4],
        _ => true,
    };
    if ok {
        game.doors.push(l.sector);
    }
    ok
}
```

`#[total]` asks Rattle to prove that the function always returns and never panics. Rattle refuses this version and says what is missing:

```text
goal in_bounds-value : args.line < (length deref-l.result.now)
```

Nothing says that `line` is a line of the level. C would read whatever is there. Rust would stop the program when it happens. Rattle checks nothing while the program runs, so it wants to know now.

There are two answers. `requires { line < length game.old.lines }` leaves the question to every caller. A test settles it here, and costs one comparison:

```rattle
    if line >= game.lines.len() {
        return false;
    }
```

**Accepted.** We wrote no proof: the default tactic, one line in `proofs/Lib.antt`, found it.

## 2. Now break it

The enum of the cards goes blue, **yellow**, red. The cases of the switch go blue, **red**, yellow. So it is easy to write this:

```rattle
        134 | 135 => game.cards[1] || game.cards[4],
```

The red door now opens with the yellow key. **Accepted.** The function returns, and it reads no memory that isn't its own. That is all we had asked.

This isn't a rare case. We changed our proved port in 300 random places. Of the 179 changes after which we saw the game behave differently, Rattle accepted 170. One of them opened locked doors without a key.

## 3. Ask for a rule

A contract says what a function promises. This is the rule in words: *a red line does nothing for a player who has neither the red card nor the red skull.*

```rattle
    ensures red {
        (l : types.Line) → get_elem? game.old.lines line ≡ Some l → (l.special ≡ 134) ⊎ (l.special ≡ 135)
          → get_elem? game.old.cards 2 ≡ Some false → get_elem? game.old.cards 5 ≡ Some false → game.new ≡ game.old
    }
```

Read `→` as "if … then", `⊎` as "or" and `≡` as "equals". `game.old` is the game before the call, and `game.new` the game after it.

The right version is still accepted, again without a proof by hand. The one with the yellow key is refused, with a goal that names the clause: `returns-clause-red`.

A refusal says that this proof wasn't found, not that the code is wrong. So look for an input that breaks the clause. Here it is line 134 and a player with only the yellow card.

## 4. Is the rule enough?

Replace the end of the function with `false`, so that no door ever opens. **Accepted**: a game in which nothing moves breaks no rule about what mustn't move.

A rule stops the mistake that you thought of. To stop the others, say what the function computes. That goes into `specs/Lib.antt`:

```antt
-- The card or the skull of a colour: 0 blue, 1 yellow, 2 red.
abbrev pub holds : ℕ → List Bool → Bool
holds colour cards = get_or cards colour false || get_or cards (colour + 3) false

-- What each kind of line asks for.
abbrev pub allowed : ℕ → List Bool → Bool
allowed special cards =
    cond (eqb special 99 || eqb special 133) (holds 0 cards)
      (cond (eqb special 134 || eqb special 135) (holds 2 cards)
        (cond (eqb special 136 || eqb special 137) (holds 1 cards) true))

abbrev pub opening : ℕ → Game → Game
opening sector g = record g { doors = g.doors ++ [ sector ] }
```

And the function promises just that, for its result and for the game that it leaves behind:

```rattle
    ensures outside { length game.old.lines ≤ line → result ≡ false }
    ensures answer { (l : types.Line) → get_elem? game.old.lines line ≡ Some l → result ≡ specs.allowed l.special game.old.cards }
    ensures shut { result ≡ false → game.new ≡ game.old }
    ensures opens { (l : types.Line) → get_elem? game.old.lines line ≡ Some l → result ≡ true → game.new ≡ specs.opening l.sector game.old }
```

This time one goal is left for us: if `line` is past the end, there is no line `l` to speak of. Rattle prints the name of the goal and the lines to paste, and the proof is one step:

```antt
use_line-returns-then-line-len-clause-answer known l at =
  let inside = at_bound known.args.game.old.lines known.args.line at in grind (inside)
```

| Version | Safety | The rule | The full contract |
|---|---|---|---|
| right | accepted | accepted | accepted |
| red door, yellow key | **accepted** | refused | refused |
| no door ever opens | **accepted** | **accepted** | refused |

On 13 small functions of the port, the full contract refused all 241 wrong changes that we made, and safety alone refused 4 of 273. But the contracts and their proofs took the agents about six times the tokens. Spend it where a mistake would hurt.

## 5. Ask C as well

Write the wrong index in the specification too, and Rattle accepts the code: both say the same, and both are wrong. No prover can notice that.

So ask the program that you started from. Here a loop is enough: 256 kinds of line and 64 sets of keys give 16 384 answers. The version with the full contract gives the same as C in all of them. The one with the same mistake twice differs in 48.

A whole game has too many inputs for that, so we compared its state with C's after every step of recorded and random play. Choose those inputs widely. Our port had passed four recorded demos, 23 384 steps, and still had four wrong rules. A bot on all 36 maps found them in minutes.

## What C doesn't tell you

Each of these is a goal in Rattle, because C leaves it undefined or up to the compiler:

| C | Rattle asks you to prove | A version that it accepts |
|---|---|---|
| `a + b` on `int` | the sum fits | `a.wrapping_add(b)` |
| `a / b` | `b` isn't 0, and the result fits | test for 0, then `a.wrapping_div(b)` |
| `(int) x` of an `int64_t` | the value fits | write the wrap-around out, as [`trunc_i32`](../crates/fixed/src/lib.rt) does |
| `a << n` | `n` is less than 32 | `a << (n & 31)` |
| `abs(a)` | `a` isn't `INT_MIN` | `a.wrapping_abs()` |

`x as i32` isn't what it is in Rust: without its proof, you can't count on getting the low 32 bits.

Don't take the last column by habit: a division by 0 stops a C program on x86-64, and the test hides it. Each goal is a question about the C program, and some answers are surprising. Doom looks for the victims of an explosion within a distance that was meant to have a margin of 32 units, but a shift overflows and the margin is lost. A port that "corrects" it plays another game. We wrote down each place where C's behaviour isn't defined: [what Doom hid](what-doom-hid.md).

## The order that worked

1. Port the function as it is, with `#[total]` or `#[never_panics]`. Let the goals show you what C assumed.
2. Answer them with tests or `requires`, and not with `proved = False`.
3. Compare with C, on inputs that you didn't choose by hand.
4. Pick the functions where a mistake would hurt, and write what they compute. Take that from the documentation or the data, and not from the code that you have just written.
5. Break the code on purpose. If Rattle still accepts it, the contract says too little.

## Run it yourself

[Build and check](../README.md#build-and-check) says what you need. Then, from the root of this repository:

```bash
guide/check.py        # every version above, and the 16 384 answers
guide/check.py 5      # one of them, with all that Rattle says about it
```

The full version is [`guide/door`](../guide/door/src/lib.rt), and the C is [`guide/c/table.c`](../guide/c/table.c). In the port, the function is `ev_do_locked_door` in [`crates/play/src/spec.rt`](../crates/play/src/spec.rt), with [the rules of the game](../LAWS.md) as its contract.

The numbers about changes and costs are from [*Proved, and Wrong*](https://doi.org/10.5281/zenodo.25584312). AI agents wrote the port, and also this guide, which its author, Pablo M. Suárez, directed.
