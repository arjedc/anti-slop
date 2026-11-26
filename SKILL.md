---
name: anti-slop
description: Stops AI-looking output in code, UI and writing. Use when writing or reviewing code comments, READMEs, commit messages, PR text, UI/landing pages, docs or any prose the user will ship, and when the user says something "looks AI", "sounds like ChatGPT" or asks for a slop check. Includes a checker script that flags slop with line numbers.
---

# Anti-slop

Slop is output that a reader can tell came from a model without reading it closely. It costs trust. The fix is almost always to cut, not to rephrase.

Run the checker on anything before handing it over:

```
python ~/.claude/skills/anti-slop/slop_check.py FILE [FILE...]
git diff | python ~/.claude/skills/anti-slop/slop_check.py -     # only added lines
```

Flags: `--min warn` hides notes, `--json` for machine output. Exit code 1 when any `warn` hits. It's a heuristic: read each hit, don't blindly "fix" every one. Put `slop-ignore` on a line to skip it. Fake names and factories in test/seed paths are allowed. In code files, prose rules only look at comments and strings. Tests: `python -m unittest test_slop_check` from the skill folder.

## 1. Writing

### Rules
- **No filler vocabulary.** Banned unless literal: delve, tapestry, testament, robust, seamless(ly), leverage (as a verb), utilize, elevate, empower, unlock, harness, streamline, cutting-edge, game-changer, realm, landscape, navigate (non-literal), embark, journey (non-literal), crucial/pivotal, vibrant, meticulous(ly), intricate, comprehensive, furthermore, moreover, additionally (as opener), "in today's fast-paced world".
- **Em dashes: at most one per paragraph**, and never as the default joiner. Use a period, comma, colon or parentheses.
- **No sycophantic openers or closers.** Cut "Great question!", "Certainly!", "Absolutely!", "I hope this helps", "Let me know if you have any other questions", "Happy coding!".
- **No hedging stacks.** One hedge max, and only when you're actually unsure. Cut "it's worth noting that", "it's important to note", "generally speaking", "may potentially", "arguably".
- **No "not just X, it's Y"** and no "It's not X. It's Y." reveals.
- **No rule-of-three padding.** Don't list three adjectives when one is true ("fast, reliable, and scalable").
- **No emoji bullets or emoji headers** (🚀 ✨ ✅ 💡 🔥). Plain bullets. Emoji only if the user's own voice uses them.
- **No summary-of-the-summary.** Drop "In conclusion", "In summary", "Overall," endings that restate the body.
- **Title Case Headings Everywhere** is a tell in casual docs. Use sentence case.
- **Bold sparingly.** Bold a term once, not half of every bullet.

### Before / after
Before:
> Great question! 🚀 Our robust, seamless platform empowers teams to unlock their full potential — it's not just a tool, it's a game-changer. It's worth noting that it may potentially streamline your workflow.

After:
> It cuts the review step from two days to one. Teams on the beta shipped 30% more PRs.

Before (README):
> ## ✨ Key Features
> - 🔥 **Blazing Fast**: Leverages cutting-edge caching to deliver seamless performance.

After:
> ## Features
> - Responses are cached in Redis, so repeat queries return in ~5 ms.

Before (commit): `feat: Implement comprehensive robust error handling to enhance user experience`
After: `Retry failed uploads up to 3 times`

## 2. Code

### Rules
- **Comments say why, not what.** Delete comments that restate the next line. Keep short, casual comments on the tricky parts only.
- **No section-banner comments** like `// ===== Helper Functions =====` in small files.
- **No docstrings that repeat the signature** ("Gets the user. Args: user_id: the user id. Returns: the user.").
- **No step narration** ("// Step 1: Initialize the variable").
- **No needless abstraction.** No interface with one implementation, no factory for one class, no `utils/helpers.ts` holding one function, no config object for two constants. Inline until there's a second caller.
- **No defensive noise.** Don't wrap everything in try/catch that logs and rethrows; don't null-check values the type system guarantees; no `else` after `return`.
- **No generic names**: `data`, `result`, `handleData`, `processItems`, `manager`, `MyComponent`, `temp`. Name the thing.
- **No emoji or exclamation marks in log/console strings** ("✅ Server started successfully!").
- **No leftover placeholders**: `// TODO: implement`, `// Add more as needed`, `// ... rest of code`, `your-api-key-here`.
- **Match the repo.** Follow the existing style, imports and naming over your own defaults.

### Before / after
Before:
```js
// ===== Utility Functions =====
/**
 * Calculates the total.
 * @param {Array} items - The items.
 * @returns {number} The total.
 */
function calculateTotal(items) {
  // Initialize total to zero
  let total = 0;
  // Loop through each item
  for (const item of items) {
    total += item.price; // Add price to total
  }
  return total; // Return the total
}
console.log("✅ Total calculated successfully!");
```
After:
```js
// prices are in cents, so no float drift
const cartTotal = (items) => items.reduce((sum, i) => sum + i.price, 0);
```

Before:
```ts
interface IUserService { getUser(id: string): Promise<User> }
class UserServiceImpl implements IUserService { ... }
const userServiceFactory = () => new UserServiceImpl();
```
After:
```ts
export async function getUser(id: string) { ... }
```

## 3. UI

### Rules
- **No default purple/indigo-to-pink gradients** (`from-purple-500 to-pink-500`, `#667eea → #764ba2`). Pick a palette from the brand or the content.
- **No gradient text headlines** (`bg-clip-text text-transparent`) as the default hero.
- **No glassmorphism everywhere** (`backdrop-blur` on every card).
- **No three identical feature cards with an icon in a rounded square** as the whole page. Vary layout to fit the content.
- **No stock hero copy**: "Unlock the power of…", "Revolutionize your…", "Your all-in-one solution", "Get started today".
- **No emoji as icons** in nav, buttons or cards. Use an icon set or nothing.
- **Don't round and shadow everything.** `rounded-2xl shadow-xl` on every box flattens hierarchy.
- **Real content in mocks.** No "Lorem ipsum", "John Doe", "Feature 1/2/3", "Acme Inc" in anything shipped.
- **Default fonts are a tell when paired with all of the above** (Inter + purple gradient + centered hero). Choose type on purpose.
- **Fewer animations.** No fade-up on every element on scroll.

### Before / after
Before:
```html
<section class="bg-gradient-to-r from-purple-600 to-pink-500 text-center py-24">
  <h1 class="bg-clip-text text-transparent ...">Unlock the Power of AI ✨</h1>
  <p>Revolutionize your workflow with our seamless, all-in-one solution.</p>
  <button class="rounded-full shadow-xl">🚀 Get Started</button>
</section>
```
After:
```html
<section class="bg-stone-50 py-20">
  <h1 class="text-4xl font-semibold text-stone-900">Flood alerts for your barangay, by SMS</h1>
  <p class="text-stone-600">Water-level sensors text you 30 minutes before the street floods.</p>
  <a class="bg-teal-700 text-white px-5 py-3 rounded-md" href="/signup">Add my street</a>
</section>
```

## 4. Chat replies

- Start with the answer. No "Great question", no restating the question.
- No closing offer menu ("Would you like me to also…?") unless there's a real next step.
- Use headers and bullets only when the reply is long enough to need them.
- Don't apologize unless you made a mistake; then say what was wrong, once.

## How to apply

1. Write the thing.
2. Run `slop_check.py` on it (or on the diff).
3. For each `warn`: cut the word or sentence first; rewrite only if cutting loses meaning.
4. For `note`s: judge. A literal "robust regression", a real "journey" log, or one em dash in a paragraph is fine.
5. Read it once out loud. If it sounds like a press release, cut more.
