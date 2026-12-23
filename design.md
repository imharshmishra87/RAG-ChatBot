# DESIGN SYSTEM — Minimal Functional Interface

**Version:** 1.0  
**Design philosophy:** Minimal, functional, professional  
**Default theme:** Light  
**Density:** Balanced  
**Primary accent:** Muted blue

---

## 1. Core Design Philosophy

Build interfaces that prioritize usability, clarity, consistency and simplicity.

The application must feel like professionally engineered software, not an AI-generated landing page.

Every visual element must have a functional purpose.

### Non-negotiable principles

- No gradients anywhere.
- No unnecessary decorative elements.
- No excessive animations or transitions.
- No oversized headings or unnecessarily large typography.
- No excessive rounded corners.
- No excessive shadows, glows or glassmorphism.
- No decorative background patterns.
- No random colours.
- No unnecessary icons or emojis.
- No UI components added merely to make a screen look attractive.

Prefer established design conventions over experimental visual effects.

**Design rule: If an element does not improve usability, hierarchy, feedback or comprehension, remove it.**

---

## 2. Colour System

Use a restrained, consistent colour palette.

### Primary colours

| Token | Value | Purpose |
|---|---|---|
| Primary | #2563EB | Primary actions and links |
| Primary Hover | #1D4ED8 | Hover state |
| Primary Light | #EFF6FF | Subtle highlighted backgrounds |
| Background | #FFFFFF | Main application background |
| Surface | #F9FAFB | Secondary surfaces |
| Border | #E5E7EB | Dividers and component borders |
| Text Primary | #111827 | Main content |
| Text Secondary | #6B7280 | Supporting content |
| Text Muted | #9CA3AF | Less prominent information |

### Semantic colours

| Purpose | Colour |
|---|---|
| Success | #15803D |
| Error | #DC2626 |
| Warning | #D97706 |
| Information | #2563EB |

Rules:
- Use blue primarily for interactive elements.
- Do not use accent colours for decoration.
- Maintain readable text contrast.
- Use semantic colours consistently.
- Do not introduce additional colours without a functional reason.

---

## 3. Typography

Use Inter when available. Otherwise use the system font stack.

Preferred font stack:

Inter, ui-sans-serif, system-ui, sans-serif.

### Typography scale

| Element | Size |
|---|---|
| Page heading | 24–28px |
| Section heading | 18–20px |
| Card heading | 15–16px |
| Body text | 14–15px |
| Supporting text | 13px |
| Small metadata | 12px |

Rules:
- Use font weights between 400 and 600 primarily.
- Use bold typography selectively.
- Maintain clear heading hierarchy.
- Avoid oversized hero typography.
- Avoid mixing multiple font families.
- Ensure comfortable line height.

---

## 4. Spacing and Layout

Use a consistent spacing scale based on 4px increments.

| Token | Value |
|---|---|
| XS | 4px |
| SM | 8px |
| MD | 12px |
| LG | 16px |
| XL | 24px |
| 2XL | 32px |
| 3XL | 48px |

Rules:
- Maintain consistent spacing between related elements.
- Group related information logically.
- Avoid excessive empty space.
- Avoid unnecessarily cramped layouts.
- Use alignment and spacing to establish hierarchy.
- Maintain consistent page padding.
- Use responsive layouts instead of fixed-width assumptions.

The overall density should be balanced: comfortable to read without wasting screen space.

---

## 5. Component Design

### Buttons

- Prefer simple solid backgrounds.
- Primary buttons use the primary blue.
- Secondary buttons use neutral backgrounds or borders.
- Destructive actions use semantic red.
- Use consistent button heights.
- Provide hover, focus, active and disabled states.
- Button labels must clearly describe the action.

Avoid oversized buttons and excessive pill-shaped styling.

### Inputs and Forms

- Use simple bordered input fields.
- Maintain consistent heights and spacing.
- Labels must be visible and meaningful.
- Use clear validation messages.
- Show focus states.
- Never communicate errors through colour alone.
- Associate labels with their respective controls.

### Cards

- Use cards only when they help group related information.
- Prefer subtle borders over heavy shadows.
- Use consistent padding.
- Avoid unnecessary nested cards.
- Do not place every piece of content inside a card.

### Tables

- Prioritize readability.
- Use clear column headings.
- Maintain consistent row heights.
- Provide appropriate empty, loading and error states.
- Support horizontal scrolling on smaller screens where necessary.

### Navigation

- Keep navigation predictable.
- Use clear labels.
- Highlight the active section.
- Avoid unnecessary navigation levels.
- Preserve consistent navigation behaviour across pages.

---

## 6. Border Radius and Shadows

Use restrained visual treatment.

| Component | Radius |
|---|---|
| Inputs | 6px |
| Buttons | 6px |
| Cards | 8px |
| Dialogs | 10px |

Prefer subtle borders.

Use shadows only when an element needs visual separation, such as a dropdown, popover or modal.

Never use glowing shadows or decorative elevation effects.

---

## 7. Icons

- Use one consistent icon library.
- Prefer Lucide icons if the project already uses React.
- Use icons only when they improve recognition or comprehension.
- Maintain consistent icon sizing.
- Avoid mixing icon styles.
- Provide accessible labels for icon-only buttons.
- Never use emojis as interface icons.

---

## 8. Interaction and Feedback

Every interactive component must provide appropriate feedback.

Implement:
- Hover states.
- Keyboard focus states.
- Active states.
- Disabled states.
- Loading states.
- Success feedback.
- Error feedback.
- Empty states.

Use short, functional transitions where appropriate.

Do not introduce animations simply for visual appeal.

Users should always understand:
1. Where they are.
2. What actions are available.
3. What happened after an action.
4. What they should do next.

---

## 9. Responsive Design

Design for desktop first when the application's primary workflow is desktop-oriented, but ensure proper mobile behaviour.

Requirements:
- No unintended horizontal overflow.
- Navigation must adapt to screen size.
- Forms must remain usable on mobile.
- Tables must have an appropriate mobile strategy.
- Text must remain readable.
- Interactive targets should generally be at least 44px where practical.
- Preserve content hierarchy across breakpoints.

Never solve responsiveness by simply shrinking everything.

---

## 10. Accessibility

Follow WCAG 2.2 AA principles where applicable.

- Maintain sufficient colour contrast.
- Support keyboard navigation.
- Use semantic HTML.
- Provide visible focus indicators.
- Associate form labels correctly.
- Add accessible names to icon-only controls.
- Do not rely exclusively on colour to communicate status.
- Respect reduced-motion preferences.
- Use appropriate ARIA attributes when native HTML semantics are insufficient.

---

## 11. Implementation Rules for the Coding Agent

Before implementing or modifying a UI:

1. Inspect the existing project structure.
2. Identify the existing framework and styling approach.
3. Inspect existing components and design conventions.
4. Reuse existing components where appropriate.
5. Avoid unnecessary dependencies.
6. Use reusable design tokens.
7. Keep components modular and maintainable.
8. Separate business logic from presentation where appropriate.
9. Preserve existing functionality and API contracts.
10. Never rewrite working application logic merely to improve appearance.

For React and Tailwind projects, use centralized theme tokens and reusable components.

For vanilla HTML/CSS/JS projects, use CSS custom properties and reusable styles.

Do not introduce a new frontend framework without explicit approval.

---

## 12. Prohibited Design Patterns

Never introduce these without explicit approval:

- Gradient backgrounds.
- Gradient text.
- Glassmorphism.
- Neon colours.
- Glowing borders.
- Excessive rounded cards.
- Unnecessary floating elements.
- Decorative blobs and abstract shapes.
- Excessive animated backgrounds.
- Unnecessary skeleton animations.
- Randomly coloured dashboard metrics.
- Oversized hero sections.
- Excessive use of badges.
- Decorative charts with no meaningful data.

---

## 13. UI Review Checklist

Before considering a UI implementation complete, verify:

- [ ] The interface is visually consistent.
- [ ] The layout has a clear hierarchy.
- [ ] Spacing is consistent.
- [ ] Typography is readable.
- [ ] Colours follow the design system.
- [ ] No gradients or unnecessary decorations exist.
- [ ] Components have consistent styling.
- [ ] All interactive states are implemented.
- [ ] Forms provide understandable feedback.
- [ ] The interface works on mobile and desktop.
- [ ] Accessibility fundamentals are respected.
- [ ] Existing application functionality remains intact.

---

## 14. Final Instruction

Your responsibility is not to make the interface visually impressive through decoration.

Your responsibility is to make it understandable, predictable, efficient and consistent.

When choosing between a visually elaborate solution and a simpler solution that communicates the same information more clearly, always choose the simpler solution.

Follow this design system unless the project