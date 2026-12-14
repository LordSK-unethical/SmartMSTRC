# App Animation Skill — Smart MSRTC Passenger App

## 1. Skill purpose and scope

**Skill name:** `app-animation-skill`  
**Document:** `app-animation-skill.md`  
**Scope:** Reusable design-and-implementation standard for Apple-inspired motion in modern mobile applications, with practical guidance for the Smart MSRTC Flutter passenger app.

This skill teaches a coding agent how to **decide whether to animate, design the motion, implement it in Flutter, evaluate it, and refine it**. It is a reference and workflow, not a mandate to animate everything.

### What this skill is for
- Adding or refining motion in Flutter UI components and screens.
- Making interaction feedback, state changes, and navigation feel clear, fluid, and natural.
- Translating motion-graphics principles (from the referenced Apple-style animation report) into production Flutter UI patterns.
- Preserving Smart MSRTC's approved minimalist monochrome identity, accessibility, and performance.

### What this skill is not for
- Decorative motion that exists only to attract attention.
- Replacing good static layout with animation.
- Introducing a new visual identity (no Liquid Glass, no glassmorphism, no blue/rainbow decorative treatment).
- Adding backend, business-logic, or data changes.
- Adding sound/haptic dependencies without explicit approval.

### Source foundation (adapted, not copied)
- **Title:** *The Ultimate Apple Style Animation Guide* (report)
- **Creator:** NaughtyyJuan
- **Published:** December 26, 2025
- **Source video:** http://www.youtube.com/watch?v=5j4HmfgPCDI
- **Report topics used as foundation:** visual foundations (color/typography/composition), shape construction/morphing, text reveal animations, micro-interactions, 3D camera motion, layer effects/compositing, sound design, practical animation workflow.

**Verification note:** The techniques below are an engineering adaptation of the report's principles into Flutter/mobile UI practice. Specific After Effects behaviors/timings shown in the video have **not** been independently frame-verified in this repository; treat the report as design reference and validate behavior in the running app.

---

## 2. Core visual philosophy

### The central principle
**Animation should improve the user's understanding of an interface, communicate a state change, or make an interaction feel more natural. It should never exist merely to attract attention.**

### The intended aesthetic
- **Elegant** — calm, confident motion; no spectacle.
- **Minimalist** — only what supports meaning remains.
- **Fluid** — transitions connect states continuously.
- **Responsive** — feedback is immediate; motion never blocks action.
- **Purposeful** — every animation has a named job.
- **Precise** — timing, distance, and easing are deliberate.
- **Natural** — motion follows believable easing and spatial logic.
- **Premium** — restraint, consistency, and polish over novelty.
- **Consistent** — similar interactions move in similar ways.
- **Unobtrusive** — passengers can read, decide, and act without waiting.

### Decision rule
Before implementing motion, answer: *What will the user understand or feel more clearly because of this animation?* If the answer is "nothing concrete", do not animate.

---

## 3. Typography and composition

### 3.1 Color and backgrounds

Apple-inspired motion reads best on calm, high-clarity surfaces. Backgrounds are not decoration; they control contrast, depth perception, and attention.

**Guidelines**
- Prefer solid neutral canvases (black, white, restrained gray). They make motion legible and shadows believable.
- Use a restrained palette; color should communicate meaning (state, action, emphasis), not decorate.
- Maintain strong text contrast and a clear hierarchy (primary content > secondary > tertiary).
- Background/surface tone affects perceived elevation: a subtle shadow reads differently on pure white than on pure black. Tune shadows per theme.
- Excessive gradients, saturated decorative colors, and noisy textures weaken a minimalist interface and compete with motion.

**Smart MSRTC monochrome identity (must preserve)**

| Role | Dark (AMOLED) | Light |
|---|---|---|
| Background | `#000000` | `#FFFFFF` |
| Primary text | White (`#FFFFFF`) | Near-black (`#111111`) |
| Secondary text | Neutral gray (`#A0A0A0`) | Neutral gray (`#777777`) |
| Content surface | Restrained charcoal (`#111111` / `#1A1A1A`) | Restrained light gray (`#FFFFFF` / `#F5F5F5`) |
| Border | `#292929` | `#E5E5E5` |
| Primary action | White on black | Near-black on white |

**Do not introduce:** blue-dominant identity, rainbow gradients, decorative accent colors, neon/glow palettes, or color-shifting animated backgrounds. Semantic colors (success/warning/error) remain restrained and functional only.

### 3.2 Typography

Typography must remain readable while moving.

**Guidelines**
- Use a clear type hierarchy (headline, title, body, label) with consistent weights. Motion should not be needed to distinguish hierarchy.
- Animate text with small offsets and smooth easing; avoid large travel, rotation, or scaling that harms legibility.
- Preserve line height, spacing, and alignment during transitions; reflow/jump is a layout bug, not motion.
- Keep essential information readable immediately. Never delay critical passenger content behind a slow reveal.
- Title/subtitle entrances should feel related (same direction/tempo family, slight stagger), not independent.

**Font reference (aesthetic only)**
- **SF Pro Display** is a useful visual reference for the Apple-inspired aesthetic.
- **Do not assume SF Pro is available on Android.** Do not bundle SF Pro (or any font) without confirming licensing and project approval.
- **Flutter rule for Smart MSRTC:** prefer the application's existing font configuration (`ThemeData` / platform defaults) unless there is a justified, approved reason to change it. Use platform-appropriate fonts and fallbacks. Verify legibility with the existing Material 3 text theme.

### 3.3 Spatial balance

- Use generous negative space; animated elements need room to move without colliding.
- Keep consistent alignment and stable anchors (edges, baselines, centers). A moving element should feel anchored to the layout grid.
- Centered compositions are appropriate for focused moments (empty states, onboarding panels), but do not force-centering where a list/detail layout is clearer.
- Avoid overcrowded animated layouts; if many elements move at once, reduce count, distance, or stagger.
- Maintain spatial consistency between states: an element that opens a detail should originate from its own position.
- **Animation must not compensate for poor layout design.** Fix spacing, hierarchy, and structure first.

---

## 4. Core motion principles

### 4.1 Motion should have a purpose

Every animation must serve at least one purpose (name it in code review/PR notes for non-obvious cases):

1. **Communicate a state change** — loading → loaded, selected → unselected, expanded → collapsed.
2. **Show relationship between screens/elements** — where a detail came from, what a sheet belongs to.
3. **Confirm a user action** — tap, toggle, submit, save.
4. **Reveal information progressively** — disclose secondary content without overwhelming.
5. **Establish hierarchy** — what is primary now vs. what receded.
6. **Guide attention** — direct the eye to a meaningful change (used sparingly).
7. **Provide interaction feedback** — pressed, focused, dragging, refreshing.
8. **Make navigation feel continuous** — preserve context across route/view changes.

**Avoid:** animation with no named purpose, looping decorative motion, attention-seeking effects, motion that delays task completion.

### 4.2 Easing

Easing defines how motion feels. The wrong curve makes good timing feel wrong.

| Type | Feel | Use | Avoid when |
|---|---|---|---|
| **Linear** | constant speed, mechanical | progress bars tied to real progress, rotation at constant rate (rare) | almost all UI transitions; feels robotic/unfinished |
| **Ease-out** (`decelerate`) | fast start, gentle settle | elements entering/responding to user input; most micro-interactions | exits that should feel "leaving" |
| **Ease-in** (`accelerate`) | gentle start, fast exit | elements leaving/dismissing | entrances (feels sluggish to start) |
| **Ease-in-out** | smooth both ends | on-screen repositioning/morphing where element stays in context | direct input feedback (can feel slightly laggy) |
| **Spring** | natural settle, can overshoot slightly | small physical-feeling feedback (toggles, sheets settling) when tuned subtly | critical content, large moves, data-dense screens |
| **Elastic/bounce** | pronounced overshoot/oscillation | very rare celebratory moments (only with explicit approval) | routine navigation, forms, lists, tickets, alerts, business/utility UI |

**Recommendation:** default to restrained, natural deceleration. Start with ease-out for entrances/feedback, ease-in for exits, ease-in-out for on-screen moves. Use spring only when a physical settle genuinely improves understanding; keep damping high and overshoot minimal.

**Flutter curves (practical mapping)**
- `Curves.easeOut` — default for entrances and tap feedback.
- `Curves.easeOutCubic` — slightly crisper deceleration; good for small reveals/slides.
- `Curves.easeInOut` — on-screen position/size changes.
- `Curves.fastOutSlowIn` — Material-like standard transition; good general-purpose.
- `Curves.easeInOutCubic` — smooth morph/resize when `fastOutSlowIn` feels too standard.
- `Curves.easeInCubic` / `Curves.easeIn` — exits/dismissals.
- `Curves.linear` — only for real-time progress or continuous mechanical indicators.
- `Curves.elasticOut` / `Curves.bounceOut` — **restricted use only** (explicit justification, never for core passenger flows).
- `SpringSimulation` / `SpringDescription` (via `AnimationController.animateWith` or `physics_simulation` patterns) — for subtle physical settle; tune mass/stiffness/damping conservatively. Prefer a mild ease-out if tuning is uncertain.

**Do not prescribe one curve for every animation.** Choose by interaction type, distance, and whether the element is entering, exiting, or moving in place.

### 4.3 Duration and pacing

Durations are **starting points**, not rigid rules. Tune by distance, size, complexity, and device feel.

| Category | Starting range | Notes |
|---|---:|---|
| Micro-interaction (press, toggle, icon) | 100–180 ms | must feel immediate |
| Button feedback (press/release) | 80–150 ms | feedback on touch-down can be near-instant |
| Small icon/state transition | 150–220 ms | opacity/scale/rotation |
| Content reveal (small block) | 180–280 ms | fade+small slide |
| Card/panel expand-collapse | 200–320 ms | depends on height delta |
| List item stagger (per item offset) | 30–60 ms | cap total sequence; do not delay whole list |
| Page/route transition | 220–350 ms | keep navigations snappy |
| Bottom sheet/modal presentation | 220–360 ms | include scrim fade |
| Tab/content switch (in-place) | 150–250 ms | avoid full-screen fade |
| Complex morph / shared-element | 250–400 ms | only when continuity is clear |
| Shimmer/skeleton (if used) | 1000–1600 ms loop | subtle; prefer static skeleton for low motion |

**Pacing rules**
- Prioritize perceived responsiveness. The UI should acknowledge input within ~100 ms (visual state change), even if a longer transition follows.
- Larger travel/size change needs slightly more time; small changes need less.
- Exit can be slightly faster than enter.
- Never make an animation block an action the user can already take (e.g., don't delay navigation until a decorative animation finishes).
- For staggered sequences, cap total duration (e.g., first 6–8 items staggered, rest appear immediately).
- "Snappy but soft": quick response + smooth deceleration.

### 4.4 Continuity

Continuity keeps users oriented.

- **Maintain spatial relationships.** Elements should move from/to places that make spatial sense.
- **Shared-element transitions** (`Hero`, or custom route transitions) connect a source and destination when they represent the same concept (card → detail). Use sparingly and only when the element identity is clear.
- **Geometry-based transitions.** Morph size/radius/position rather than cross-fading unrelated layouts.
- **Morph related shapes.** A chip that becomes a selected chip should transform, not disappear and reappear.
- **Avoid unnecessary screen-wide fades.** Fades erase spatial context; prefer slide+fade with small offset or shared-axis movement.
- **Avoid abrupt changes when a natural transition is possible** — but also avoid forcing a transition where an instant change is clearer (e.g., critical error state).
- Keep direction consistent: forward navigation moves content in a consistent axis; reverse undoes it.

---

## 5. Easing and timing reference

### Easing quick reference (Flutter)

| Intent | Recommended | Flutter | Notes |
|---|---|---|---|
| UI entrance / response to tap | Ease-out | `Curves.easeOut`, `Curves.easeOutCubic` | Fast acknowledgement, soft settle |
| UI exit / dismissal | Ease-in | `Curves.easeIn`, `Curves.easeInCubic` | Leaves quickly without lingering |
| On-screen move / resize / morph | Ease-in-out | `Curves.easeInOutCubic`, `Curves.fastOutSlowIn` | Smooth both ends |
| Standard route transition | Standard | `Curves.fastOutSlowIn` | Safe default |
| Shared-axis / subtle page shift | Ease-in-out | `Curves.easeInOut` | Pair with small offset |
| Physical settle (rare) | Mild spring | `SpringSimulation` (high damping) | Tune carefully; no big overshoot |
| Real progress indicator | Linear | `Curves.linear` | Only when representing real linear progress |
| Playful bounce (restricted) | Elastic/bounce | `Curves.elasticOut` / `Curves.bounceOut` | Avoid in core passenger flows |

### Duration quick reference

| UI pattern | Duration | Curve starting point | Motion |
|---|---:|---|---|
| Button press scale/overlay | 80–120 ms | easeOut | 1.0 → 0.98/0.96 → 1.0 (or pressed state) |
| Toggle thumb/color | 120–180 ms | easeInOut / mild spring | position + color |
| Icon swap (search/close, etc.) | 150–200 ms | easeOut | fade/scale through `AnimatedSwitcher` |
| Tab selection indicator | 180–240 ms | easeInOutCubic | indicator slides; icon/label color |
| Focus ring / field activation | 120–180 ms | easeOut | border/color/label transition |
| Tooltip/snackbar enter | 150–220 ms | easeOutCubic | small slide + fade |
| Tooltip/snackbar exit | 120–180 ms | easeIn | fade/slide out |
| Card expand/collapse | 220–300 ms | easeInOutCubic | size + content fade |
| Bottom sheet open | 260–320 ms | easeOutCubic | slide up + scrim fade |
| Bottom sheet close | 200–260 ms | easeInCubic | slide down |
| Dialog enter | 180–240 ms | easeOut | fade + slight scale (0.96→1.0) |
| Dialog exit | 120–180 ms | easeIn | fade |
| Page push | 240–320 ms | fastOutSlowIn | shared-axis/slide+fade |
| Page pop | 220–280 ms | fastOutSlowIn | reverse |
| List stagger interval | 30–50 ms/item | easeOut | max 6–8 items, then immediate |
| Skeleton/placeholder | 1200–1500 ms | linear | very subtle; disable for reduced motion |

### Pacing checklist
- [ ] User sees feedback within ~100 ms of input.
- [ ] Animation does not delay navigation or data submission.
- [ ] Enter is not sluggish; exit is not lingering.
- [ ] Total stagger does not exceed ~300–400 ms for visible items.
- [ ] Motion distance matches duration (small move = short duration).

---

## 6. Shape and component animation

The report's After Effects shape-layer/rigging concepts map to Flutter as **state-driven geometry changes** with coordinated controllers.

### Concepts translated

| After Effects / motion-graphics concept | Flutter/app equivalent |
|---|---|
| Shape layer path morph | `CustomPainter` path interpolation, or simple `AnimatedContainer`/`Decoration` changes for rounded rects |
| Null/parent rigging | Shared `AnimationController`, parent `AnimatedBuilder`, nested transforms with clear origin |
| Grouped property animation | One controller driving multiple `Tween`s/`CurvedAnimation`s |
| Anchor point control | `Transform` alignment/origin, `Alignment`, `FractionalOffset` |
| Shape expansion/collapse | `AnimatedSize`, `SizeTransition`, `ClipRect` + size/slide animation |
| Mask/reveal | `ClipRect`, `ClipRRect`, `AnimatedClipRect` patterns, `ShaderMask` only when justified |

### Practical component patterns

#### Rounded rectangle / capsule transitions
- Use `AnimatedContainer` for simple border-radius/color/size changes (implicit).
- Use `TweenAnimationBuilder<BorderRadius?>` or a controller-driven `DecorationTween` for explicit control.
- Keep radii consistent with tokens (`AppRadii.card`/`md`/`pill`). Morph pill ↔ rounded rect only when it communicates state (e.g., filter chip selected).

#### Expanding and collapsing panels
- Prefer `AnimatedSize` + `AnimatedSwitcher`/fade for simple content reveal.
- For precise control, use `SizeTransition` with `AnimationController` (explicit) and `ClipRect`.
- Avoid animating from `height: 0` with unconstrained layout hacks; use proper size transition widgets.
- Keep expand/collapse 220–300 ms, ease-in-out.

#### Button-to-detail / card transitions
- Use `Hero` only when source and destination represent the same element and the geometry is simple.
- For complex cards, prefer a route transition with shared-axis/slide+fade; forcing a broken Hero is worse than no Hero.
- Ensure the Hero tag is unique and stable.

#### Icon state transitions
- Use `AnimatedSwitcher` for icon glyph swaps (e.g., menu/close, play/pause) with a small scale+fade transition.
- Use `AnimatedIcon` where a Material animated icon exists.
- For custom icons, animate rotation/scale/opacity with `AnimatedBuilder`.

#### Coordinated group animations
- Drive related properties from one `AnimationController` using `Interval`s for stagger.
- Example: container expands (0.0–0.6), content fades in (0.3–1.0), icon rotates (0.0–1.0).
- Keep one owner for the controller; dispose it.

#### Parent-child animation relationships
- Parent controller defines timeline; children read derived animations.
- Use `CurvedAnimation`/`CurveTween` per property when curves differ.
- Avoid creating child controllers that drift out of sync.

### Flutter tool selection

| Need | Preferred tool | Why |
|---|---|---|
| Simple property change (color, size, padding, radius) | `AnimatedContainer`, `AnimatedPadding`, `AnimatedAlign`, `AnimatedOpacity` | Implicit, minimal code |
| Swap widget/content | `AnimatedSwitcher` | Handles old/new transition |
| Size change to fit content | `AnimatedSize` | Implicit size animation |
| Positioned change in Stack | `AnimatedPositioned` | Implicit layout move |
| One-off tweened build | `TweenAnimationBuilder` | No controller lifecycle to manage |
| Shared element route | `Hero` | Built-in continuity |
| Precise/complex/coordinated | `AnimationController` + `Tween` + `AnimatedBuilder` / `CurvedAnimation` | Full control |
| Custom drawing/paths | `CustomPainter` | Only when widgets cannot express it |
| Explicit route transition | `PageRouteBuilder` / `GoRouter` transitions / platform route | Controlled navigation motion |

### Implicit vs explicit

**Use implicit animations** (`AnimatedContainer`, `AnimatedOpacity`, etc.) when:
- State toggles between known values.
- No need to orchestrate multiple phases.
- No need to listen for completion/status.
- No need to reverse/loop interactively.

**Use explicit animations** (`AnimationController`) when:
- Multiple properties must be coordinated.
- You need staggered intervals.
- You need completion callbacks, status listeners, or gesture-driven progress.
- You need to pause/reverse/seek.
- Performance requires avoiding implicit animation side effects.

**Rule:** Do not use complex custom animation code where a standard Flutter animation widget is sufficient.

---

## 7. Text and content reveal animations

Text is primary passenger information (routes, times, stops, ticket status). Motion must never make it harder to read.

### 7.1 Slide-up text reveal

Use for headlines/section titles entering a view when it adds continuity.

**Pattern**
- Initial: opacity 0 (or 0.6) + small Y offset (8–16 px down, or 4–8% of text height).
- Final: opacity 1 + Y offset 0.
- Duration: 180–280 ms. Curve: `easeOutCubic`.
- Clip when appropriate (reveal from a mask/clip box) so text appears to rise into place rather than floating over unrelated content.

**Flutter**
```dart
// Simple implicit pattern (one-shot on build/key change)
TweenAnimationBuilder<double>(
  tween: Tween(begin: 12.0, end: 0.0),
  duration: const Duration(milliseconds: 220),
  curve: Curves.easeOutCubic,
  child: Text('Plan your journey', style: Theme.of(context).textTheme.headlineMedium),
  builder: (context, dy, child) => Opacity(
    opacity: (1 - (dy / 12)).clamp(0.0, 1.0),
    child: Transform.translate(offset: Offset(0, dy), child: child),
  ),
);
```

For clip-reveal, wrap in `ClipRect` and animate alignment/offset. Keep movement small.

### 7.2 Word-by-word reveal

Use sparingly (hero headline/onboarding moment), not for routine data.

**Guidelines**
- Split by words (preserve whitespace/punctuation). Animate opacity/slide per word with stagger.
- Stagger: 30–60 ms per word; total cap ~600–800 ms.
- Preserve reading order (left-to-right / locale direction). Do not randomize.
- Avoid excessively slow reveals; passenger-critical info should be visible immediately.
- Provide reduced-motion fallback: show full text immediately.

**Flutter approach**
- Split string into words; render as `Wrap` of `TweenAnimationBuilder`/explicit-interval animations.
- Drive from one `AnimationController` with `Interval` per word to keep sync.
- For simple cases, prefer a single block reveal over word-by-word.

### 7.3 Staggered list animation

Use for small, newly revealed result sets or section content.

**Guidelines**
- Animate first visible items only (e.g., 6–8). Remaining items render immediately.
- Per-item: small fade + 8–12 px translateY. Duration 180–260 ms, curve easeOut.
- Interval: 30–60 ms between items. Total sequence < 400 ms.
- Do not animate on every scroll/frame; animate on initial reveal or meaningful filter change.
- Never make scrolling wait for animation. Lists must remain scrollable immediately.
- Avoid staggering large lists (performance + annoyance).

**Flutter**
```dart
// In a ListView.builder, animate only initial visible range.
Widget _staggeredItem(BuildContext context, int index, Widget child) {
  if (index > 7) return child; // no animation for later items
  final delay = Duration(milliseconds: 40 * index);
  return TweenAnimationBuilder<double>(
    tween: Tween(begin: 0.0, end: 1.0),
    duration: const Duration(milliseconds: 220) + delay,
    curve: Curves.easeOutCubic,
    builder: (context, v, _) => Opacity(
      opacity: v,
      child: Transform.translate(offset: Offset(0, (1 - v) * 10), child: child),
    ),
  );
}
```
For production, prefer an explicit controller or a keyed animation so it runs only on intended state changes.

### 7.4 Text state transitions

| Transition | Motion | Notes |
|---|---|---|
| Loading → loaded | Cross-fade content (`AnimatedSwitcher` 180–220 ms) | Keep layout stable; avoid jump |
| Empty → populated | Fade + small slide-up for content block | Show empty state immediately, no delay |
| Error → recovered | Cross-fade; optionally subtle color transition on status | Ensure error is readable immediately |
| Selected/unselected label | Color/weight transition via `AnimatedDefaultTextStyle` | 120–180 ms |
| Number/count change | `AnimatedSwitcher` with vertical slide | Only for meaningful counters |

**Rule:** Essential passenger information (times, route numbers, stop names, ticket status, alerts) must be readable immediately. Do not gate it behind decorative reveals.

---

## 8. Micro-interactions

Micro-interactions are the most common animations in Smart MSRTC. They must be fast, clear, and restrained.

### Standards

| Interaction | Recommended motion | Duration | Curve |
|---|---|---:|---|
| Button press | subtle scale (1.0→0.98) or ink/overlay; release to 1.0 | 80–120 ms | easeOut |
| Filled button state change | color/elevation transition | 120–180 ms | easeInOut |
| Icon button tap | overlay + optional tiny scale | 80–120 ms | easeOut |
| Icon state change | `AnimatedSwitcher` fade/scale | 150–200 ms | easeOut |
| Toggle/switch | thumb position + track color | 150–200 ms | easeInOut / mild spring |
| Tab selection | indicator slide + icon/label color | 180–240 ms | easeInOutCubic |
| Bottom nav selected item | icon/label color + subtle indicator; no bounce | 180–240 ms | easeInOut |
| Search activation | field expand/focus, results fade in | 180–260 ms | easeOutCubic |
| Input focus | border/label color transition | 120–180 ms | easeOut |
| Loading indicator | standard `CircularProgressIndicator`; skeleton only if subtle | n/a | linear/system |
| Pull-to-refresh | platform-native `RefreshIndicator` | native | native |
| Expand/collapse | size + chevron rotation | 200–300 ms | easeInOutCubic |
| Success feedback | checkmark fade/scale in, restrained | 180–260 ms | easeOut |
| Error feedback | clear color/icon state; optional small shake only if critical and subtle | 120–180 ms | easeOut |
| Chip selection | color/border/radius transition | 120–180 ms | easeInOut |

### How to apply

- **Subtle scaling:** 0.97–0.99 for press; never below 0.95 for normal controls.
- **Small positional changes:** 2–12 px for reveals; 0–4 px for feedback.
- **Opacity:** useful for appearing/disappearing secondary content; avoid long fades for primary content.
- **Color transitions:** use `AnimatedContainer`/theme-driven transitions for state.
- **Shape transformations:** small radius/size changes tied to state.
- **Restrained spring feedback:** only for small physical controls (e.g., toggle) with high damping and minimal overshoot.

### Avoid
- Large bouncing effects.
- Continuous decorative animations (looping glows, pulsing icons with no meaning).
- Unnecessary shaking (especially for routine validation).
- Aggressive glowing.
- Excessive shimmer.
- Animations that obscure the control's purpose or label.
- Delayed response to "feel premium" — premium is fast and calm.

---

## 9. Depth, shadows, and compositing

Depth in Smart MSRTC comes from layout, surface tone, borders, and subtle shadow — not from glass effects.

### Layer separation
- Separate background, content surface, floating controls, and modal layers clearly.
- Use elevation/shadow sparingly and consistently. In dark AMOLED theme, prefer border/tonal separation over heavy drop shadows.
- Shadows should be soft, low-opacity, and physically plausible (small y-offset, moderate blur).

### Highlights and surfaces
- Use restrained surface tones (`#111111`/`#1A1A1A` dark, `#F5F5F5`/`#EEEEEE` light) to indicate grouping.
- Borders are primary separators in this monochrome system; keep them subtle (`#292929` dark, `#E5E5E5` light).

### Clipping and opacity
- Clip during reveals/morphs to prevent content spilling.
- Avoid animating opacity on large complex subtrees unnecessarily (can trigger save-layer costs). Prefer animating smaller elements.
- Use `AnimatedOpacity` for simple fades; for transitions in routes, prefer framework transitions.

### Blur and compositing
- Blur is expensive and visually strong. Do not use blur as default decoration.
- `BackdropFilter` is **not allowed** for Smart MSRTC UI styling (no frosted glass). Only consider it if a future explicitly approved design requires it, and then profile heavily.
- Use `RepaintBoundary` only when profiling shows a benefit.

### Project-specific constraint (critical)

**Smart MSRTC uses the previously approved minimalist monochrome UI, not Liquid Glass.**

Therefore:
- **Do not introduce Liquid Glass.**
- **Do not introduce glassmorphism.**
- **Do not add frosted-glass navigation.**
- **Do not add blur to components merely to create visual depth.**
- **Do not use the After Effects glassmorphism workflow as an application UI requirement.**

The report's glass/bevel motion-graphics techniques may be understood as general compositing concepts, but they **must not override** the approved visual direction. Prefer subtle shadows, clean surfaces, restrained highlights, and natural movement.

---

## 10. Advanced 3D motion

3D is a **rare, purposeful** tool for mobile UI. Most Smart MSRTC interactions need no 3D.

### When (rarely) appropriate
- A subtle perspective tilt on a ticket/card preview to suggest physicality (only if clearly useful).
- A small parallax effect in a hero/empty-state illustration (with reduced-motion fallback).
- A flip transition for a ticket front/back (only if it clarifies structure).

### When not appropriate
- Routine navigation, lists, forms, settings, alerts.
- Any effect that reduces readability, causes motion discomfort, or adds GPU cost without meaning.
- Turning passenger navigation into a 3D showcase.

### Flutter tools
- `Transform` widget for simple transforms.
- `Transform.scale`, `Transform.rotate`, `Transform.translate` for isolated axes.
- `Matrix4.identity()..setEntry(3, 2, 0.001)..rotateX(...)` for perspective. Keep perspective subtle.
- `AnimatedBuilder`/`TweenAnimationBuilder` to animate transform values.
- `PerspectivePageView`-style effects only for deliberate carousel contexts.

**Guidelines**
- Keep rotation small (typically 1–6 degrees for tilt).
- Maintain text legibility; never rotate body text.
- Provide reduced-motion fallback (no tilt/parallax).
- Test on low-end devices for jank.

---

## 11. Sound and haptics

The report includes sound-design principles. In mobile product UI, sound/haptics must be even more restrained.

### Principles
- **Synchronize audio with motion** if sound exists: sound onset should match the visual event.
- **Tactile feedback** (haptics) is usually better than audible UI sounds on mobile.
- Sound cues must be short, soft, and meaningful (confirmation/error) — never decorative loops.
- Respect silent mode, system volume, Do Not Disturb, and user preferences.
- Avoid sounds on frequent actions (typing, scrolling, routine taps).

### Accessibility
- Do not rely on sound alone to communicate state.
- Provide visual feedback for every audible/haptic cue.
- Haptics should be optional/appropriate; avoid excessive vibration.

### Smart MSRTC rule
- **Do not introduce sound effects by default.**
- **Do not add audio dependencies without explicit approval.**
- **Prefer existing platform haptics where appropriate** (e.g., subtle selection feedback via platform/widgets that already support it), and only when it adds clarity.
- Any optional audio feedback must be: justified, user-controlled, silent-mode-aware, and documented.

---

## 12. Flutter implementation guidelines

### 12.1 Animation architecture

- **Reusable components:** Extract repeated animation patterns (e.g., fade-slide-in, press-scale) into small widgets/helpers only after 2–3 real uses. Avoid premature abstraction.
- **Controller lifecycle:** `initState` create, `dispose` dispose. Always dispose `AnimationController`, `CurvedAnimation` (if stored separately in older patterns), and any listeners.
- **State management integration:** Animation state is usually local widget state (`StatefulWidget` / `TickerProviderStateMixin`). Do not push transient animation values into global app state unless needed.
- **Animation ownership:** The widget that creates a controller owns and disposes it.
- **Avoid duplicated controllers:** One controller per coordinated motion group.
- **Avoid unnecessary rebuilds:** Use `AnimatedBuilder` with `child` parameter for static subtree; avoid `setState` on every tick for large trees.
- **Choose the right tool:** implicit for simple toggles; explicit for coordinated/gesture-driven.

**Minimal explicit pattern**
```dart
class _PanelState extends State<Panel> with SingleTickerProviderStateMixin {
  late final AnimationController _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 240),
  );
  late final Animation<double> _size = CurvedAnimation(
    parent: _c,
    curve: Curves.easeInOutCubic,
    reverseCurve: Curves.easeInCubic,
  );

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  void _toggle() => _c.isDismissed ? _c.forward() : _c.reverse();

  @override
  Widget build(BuildContext context) {
    return SizeTransition(
      sizeFactor: _size,
      axisAlignment: -1,
      child: const _PanelBody(),
    );
  }
}
```

### 12.2 Performance

- **Target 60 fps (or device refresh rate).** Profile with Flutter DevTools Performance/Timeline.
- **Avoid excessive simultaneous animations.** Especially on list screens and low-end devices.
- **Avoid repainting large areas unnecessarily.** Isolate animated subtrees.
- **`RepaintBoundary` only where beneficial.** Overuse wastes memory.
- **Avoid unnecessary opacity/clipping layers.** `Opacity` on complex widgets can be expensive; prefer `AnimatedSwitcher`/fade transitions scoped to small areas. `ClipRect`/`ClipRRect` are cheap but not free.
- **Avoid expensive blur effects.** No `BackdropFilter` for decorative UI.
- **Avoid animating layout-heavy properties continuously** when transform/opacity would suffice.
- **Profile complex animations.** Do not claim performance improvement without measurement.
- **Keep scrolling smooth during animations.** If a reveal causes jank during scroll, remove or simplify it.

### 12.3 Responsive behavior

- Support different screen sizes (small phones to large/tablets/web widths).
- Avoid fixed pixel positions that break on smaller screens; use layout constraints, `Flexible`/`Expanded`, and alignment.
- Support text scaling (large accessibility font sizes). Animated containers must not clip/overflow enlarged text.
- Respect safe areas (`SafeArea`, padding).
- Handle keyboard appearance (search/forms): avoid animations that fight keyboard insets.
- Test landscape where relevant.

### 12.4 Lifecycle

- Dispose controllers in `dispose()`.
- Stop repeating animations when screen is inactive/not visible (e.g., tab offscreen). Use `TickerMode`/visibility-aware logic where appropriate.
- Do not start animations after dispose; guard async callbacks with `if (!mounted) return;`.
- Handle navigation: cancel/ignore pending animation callbacks on disposed widgets.
- For route-aware pauses, consider `RouteAware`/`TickerMode`.

### 12.5 Testing

- **Widget tests** for important animated states: initial state, final state, and key midpoints when practical.
- Use `tester.pump()` / `pump(duration)` to advance frames.
- Verify transitions complete (`pumpAndSettle()` where appropriate; avoid for infinite animations).
- Verify reduced-motion behavior (see section 13/14).
- Verify animation does not block interaction (buttons tappable, fields focusable).
- Test with large text scale (`MediaQuery` textScaler).
- Golden tests only where stable and valuable; animations can make goldens flaky.

**Example widget-test pattern**
```dart
testWidgets('panel expands on tap', (tester) async {
  await tester.pumpWidget(const MaterialApp(home: Panel()));
  expect(find.text('Details'), findsNothing);
  await tester.tap(find.byType(IconButton));
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 300));
  expect(find.text('Details'), findsOneWidget);
});
```

---

## 13. Accessibility and reduced motion

Accessibility is a first-class requirement. Motion must never harm comprehension, comfort, or task completion.

### Core rules
- **Reduced motion support:** respect system accessibility settings. On Flutter, check `MediaQuery.maybeOf(context)?.disableAnimations` and/or `WidgetsBinding.instance.platformDispatcher.accessibilityFeatures.disableAnimations` (availability depends on Flutter version; use the API available in the project's Flutter 3.24 / Dart 3.5 environment and guard appropriately). Also consider `accessibleNavigation`/bold text/contrast settings as relevant.
- **No flashing effects.** Avoid rapid flashes, strobing, or high-frequency luminance changes.
- **No excessive parallax.** Parallax can cause discomfort; disable or minimize under reduced motion.
- **Preserve readability.** Text must remain legible during motion. No blur on text, no extreme scaling, no fast rotation.
- **Do not rely on animation alone to communicate state.** Always pair with labels, icons, color+text, selected state, or semantic announcements.
- **Respect system settings.** Reduced motion, text scaling, high contrast/bold text, screen readers.
- **Immediate access to essential information.** Passenger-critical content (times, routes, stops, prices, ticket status, alerts) must not be hidden behind mandatory animation delays.

### When reduced motion is enabled

| Normal motion | Reduced-motion behavior |
|---|---|
| Slide+fade entrance | Instant appear or simple short fade (<=120 ms) |
| Staggered list reveal | Show immediately (no stagger) |
| Shared-axis/page slide | Simple cross-fade or instant transition |
| Morph/expand animation | Instant expand/collapse or very short size change |
| Elastic/spring settle | No overshoot; use linear/easeOut or instant |
| Parallax/3D tilt | Disabled |
| Looping decorative animation | Disabled/static |
| Icon morph/spin | Simple icon swap |
| Press scale | Minimal or none; keep pressed color/state |

**Implementation pattern**
```dart
bool reduceMotion(BuildContext context) {
  final mq = MediaQuery.maybeOf(context);
  return mq?.disableAnimations ?? false;
}

// Usage: choose duration/curve/motion based on reduceMotion(context).
final duration = reduceMotion(context)
    ? Duration.zero
    : const Duration(milliseconds: 220);
```

For explicit controllers, skip forward animation or jump to end when reduced motion is active. For implicit widgets, use `Duration.zero` or conditionally render final state.

### Screen reader / semantics
- Animated state changes should not confuse semantics. Ensure `Semantics` labels reflect current state (expanded/collapsed, selected, loading).
- Avoid moving focus unexpectedly.
- Do not announce decorative animation.

### Text scaling
- Test with system font scale (e.g., 1.3x, 2.0x). Animated containers must expand/wrap; avoid fixed heights that clip.
- Staggered/revealed text must remain fully readable at large sizes.

### Contrast and monochrome
- Motion must not reduce contrast (e.g., low-opacity text during fade). Ensure minimum readable contrast in both states.
- In dark AMOLED mode, avoid bright full-screen flashes during transitions.

---

## 14. Smart MSRTC animation standards

Practical, component-specific guidance for the passenger app. These are **suggestions, not instructions to animate every component**. Prioritize clarity, performance, accessibility, and responsiveness.

| Component | Appropriate animation | Purpose | Flutter note |
|---|---|---|---|
| Bottom navigation | Smooth selected-state transition for icon/label color and indicator; no bounce/blur | Confirm selection, show current location | `NavigationBar` theme transitions or `AnimatedSwitcher`/implicit color; keep standard behavior |
| Search | Focus activation transition (field border/hint), subtle results appearance | Confirm focus, reveal results progressively | `AnimatedContainer` for field state; `AnimatedSwitcher` for results; no delay to typing |
| Journey planner | Subtle origin/destination field interaction; swap icon rotation | Show relationship between inputs, confirm action | Small icon rotation/scale; instant data updates |
| Search results | Restrained content reveal for new result sets | Progressive disclosure | Stagger first 6–8 items max; immediate on scroll |
| Route details | Expand/collapse sections for stops/schedule details | Reveal information progressively | `AnimatedSize`/`SizeTransition`; chevron rotation |
| Stop lists | Lightweight staggered reveal on first load/filter change | Guide attention, reduce visual jump | Cap total stagger < 400 ms; no stagger during fast scroll |
| Tickets | Status/detail transitions (selected ticket, expand details) | Communicate state, show relationship | `AnimatedSwitcher` for status; expand/collapse for details |
| Alerts | Subtle state changes (read/unread, new alert appearance) | Communicate state change | Color/icon/text transition; no shaking |
| Profile | Navigation transitions and section reveal | Continuity | Standard route transition; minimal internal motion |
| Settings | Toggle and selection feedback | Confirm action | Built-in Material toggles or subtle `AnimatedContainer`; 120–180 ms |
| Loading | Lightweight progress feedback | Communicate system status | `CircularProgressIndicator`/linear progress; skeleton only if subtle and static-layout-safe |
| Empty states | Restrained entrance animation (small fade/slide) | Gentle context, not decoration | One-time 180–240 ms; skip under reduced motion |
| Onboarding | Simple page/content transitions | Continuity | Page indicator + subtle content reveal; allow skip |
| Error/retry | Clear immediate state change; retry feedback | Communicate problem and recovery | No playful animation; immediate visibility |

### Smart MSRTC-specific do/don't

**Do**
- Keep dark mode true black (`#000000`) backgrounds stable during transitions.
- Use surface/border changes for hierarchy, not colored shadows.
- Make tap targets and feedback feel immediate on ticket/search flows.
- Preserve existing `NavigationBar` structure and 5-tab IA.

**Don't**
- Animate the MSRTC brand/header in a distracting way.
- Add parallax to route maps/lists by default.
- Use blue accent motion, gradient sweeps, or glass blur.
- Delay journey search results for animation.
- Animate every list item on every rebuild.

---

## 15. Repeatable animation workflow

Follow this workflow before and during any animation implementation.

1. **Understand the screen and interaction.** Read the existing widget, state flow, and user task. Identify what the user is trying to do.
2. **Identify the purpose of the animation.** Name one of the valid purposes (state change, relationship, confirmation, progressive disclosure, hierarchy, attention, feedback, continuity). If none, stop.
3. **Inspect the existing component architecture.** Find the owning widget, state, navigation pattern, and theme tokens. Prefer local change.
4. **Define the initial and final states.** Write down what changes (opacity, position, size, color, shape, content). Keep states deterministic.
5. **Decide whether animation is genuinely useful.** If it adds delay, complexity, or visual noise without clarity, do not animate.
6. **Select the simplest appropriate Flutter technique.** Implicit first; explicit only when needed; `CustomPainter` only when necessary.
7. **Choose duration and easing.** Use the starting ranges; pick curve by enter/exit/move semantics. Define reduced-motion fallback.
8. **Implement the animation.** Keep code local and readable. Wire controller lifecycle correctly. Respect tokens/theme.
9. **Test interaction behavior.** Taps, focus, scroll, keyboard, navigation still work. Animation does not block.
10. **Test reduced-motion behavior.** With animations disabled/reduced-motion path, UI remains understandable and immediate.
11. **Review performance.** Watch for jank, unnecessary rebuilds, expensive layers. Profile if non-trivial.
12. **Capture before-and-after evidence when appropriate.** Screenshots/video for visual changes (light/dark, relevant states).
13. **Document non-obvious animation decisions.** Note purpose, duration/curve choice, and reduced-motion handling in code comment or PR/issue as appropriate.

**Always establish a good static layout before animating it.**

---

## 16. Common mistakes to avoid

1. **Animating everything.** Motion loses meaning when everywhere. Animate only where it clarifies.
2. **Using animation to compensate for poor layout.** Fix hierarchy/spacing first.
3. **Overusing bounce and elastic curves.** Makes utility UI feel toy-like and distracting.
4. **Using linear motion everywhere.** Mechanical and unnatural for UI state changes.
5. **Making animations too slow.** Users feel latency; aim for quick response + soft settle.
6. **Moving content so far that spatial continuity is lost.** Large offsets feel disconnected.
7. **Animating large lists unnecessarily.** Causes jank and delays scanning.
8. **Rebuilding entire screens for tiny animation changes.** Isolate animated subtree with `AnimatedBuilder`/child.
9. **Forgetting controller disposal.** Leaks memory/tickers; always dispose.
10. **Ignoring reduced motion.** Excludes users and can cause discomfort.
11. **Ignoring text scaling.** Animated clipped containers break accessibility.
12. **Creating performance-heavy effects.** Blur, large opacity layers, simultaneous animations.
13. **Using blur and glass effects as decoration.** Violates Smart MSRTC visual direction and costs performance.
14. **Adding sound without a clear purpose.** Unexpected audio is annoying; requires approval.
15. **Making animations interfere with passenger tasks.** Never block reading, tapping, or navigation.
16. **Claiming performance improvements without measurement.** Use DevTools/profile evidence.

---

## 17. Agent execution checklist

Use this checklist before implementing any animation:

- [ ] Does this animation serve a real UX purpose? (named)
- [ ] Is the static layout already correct?
- [ ] Is the motion consistent with the application's visual identity (monochrome, no glass/blur/blue gimmicks)?
- [ ] Is the simplest appropriate Flutter technique being used?
- [ ] Is the duration appropriate (responsive, not sluggish)?
- [ ] Is the easing natural (not linear-by-default, not bouncy-by-default)?
- [ ] Does the animation preserve spatial continuity?
- [ ] Does it remain responsive (no blocked taps/navigation)?
- [ ] Does it respect reduced motion?
- [ ] Does it support text scaling and small screens?
- [ ] Are controllers/listeners disposed correctly?
- [ ] Has performance been considered/profiled when non-trivial?
- [ ] Has the animation been tested (state/interaction/reduced motion)?
- [ ] Does it improve the experience rather than merely decorate it?

---

## 18. Source references

### Primary source (foundation)
- NaughtyyJuan. *The Ultimate Apple Style Animation Guide* (report/video). Published December 26, 2025. http://www.youtube.com/watch?v=5j4HmfgPCDI
- Report sections adapted: visual foundations (color, typography, composition), shape construction and morphing, text reveal animations, micro-interactions, 3D camera motion, layer effects and compositing, sound design, practical animation workflow.

### Flutter/Dart references (for implementation; verify against project version)
- Flutter animations overview: https://docs.flutter.dev/ui/animations
- Implicit animations: https://docs.flutter.dev/ui/animations/implicit-animations
- Explicit animations / `AnimationController`: https://docs.flutter.dev/ui/animations/tutorial
- `Hero` animations: https://docs.flutter.dev/ui/animations/hero-animations
- `AnimatedSwitcher`: https://api.flutter.dev/flutter/widgets/AnimatedSwitcher-class.html
- `TweenAnimationBuilder`: https://api.flutter.dev/flutter/widgets/TweenAnimationBuilder-class.html
- Curves: https://api.flutter.dev/flutter/animation/Curves-class.html
- `SpringSimulation`: https://api.flutter.dev/flutter/physics/SpringSimulation-class.html
- Accessibility / reduced motion: https://docs.flutter.dev/ui/accessibility
- Performance best practices: https://docs.flutter.dev/perf/best-practices

### Project references (Smart MSRTC)
- `Smart MSRTC/passenger_app/lib/core/design_system/app_tokens.dart` — monochrome tokens (colors, spacing, radii, breakpoints).
- `Smart MSRTC/passenger_app/lib/app/theme/app_theme.dart` — Material 3 light/dark theme (AMOLED dark, pure white light).
- `Smart MSRTC/passenger_app/lib/features/shell/main_shell.dart` — 5-tab shell (Home, Explore, Tickets, Alerts, Profile).
- `Smart MSRTC/docs/` — project documentation (this skill lives here).

### Technical details to verify before implementation
- **Flutter/Dart version behavior:** project uses Flutter 3.24.5 / Dart 3.5.4 (`passenger_app/pubspec.yaml` environment `>=3.5.0 <4.0.0`). Confirm availability of specific APIs (e.g., `MediaQuery.disableAnimations` vs `MediaQueryData.disableAnimations`, `TextScaler` behavior) against this version.
- **SF Pro Display licensing/availability:** not bundled; do not assume installed. Use existing/project-approved fonts.
- **Haptics APIs:** if ever considered, verify platform support and user settings; no haptic/sound dependency is currently approved.
- **Performance claims:** any performance-sensitive animation should be profiled on target devices; no claim without measurement.
- **Reduced-motion API surface:** confirm exact Flutter 3.24 property names during implementation (`disableAnimations` is available on `MediaQueryData`; confirm in current SDK docs).
