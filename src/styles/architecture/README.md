# CSS Architecture

## Structure

Our CSS follows the ITCSS (Inverted Triangle CSS) methodology with CSS Modules for component isolation.

### Layers (in order of specificity)

1. **Settings** - Design tokens and CSS custom properties
2. **Tools** - Mixins and functions (if using preprocessor)
3. **Generic** - Reset, normalize, box-sizing
4. **Elements** - HTML element styles
5. **Objects** - Layout patterns (Grid, Container, etc.)
6. **Components** - UI components (via CSS Modules)
7. **Utilities** - Helper classes (!important overrides)

### File Organization

```
src/styles/
├── architecture/          # Architecture documentation
├── tokens/               # Design tokens
│   ├── colors.css
│   ├── spacing.css
│   ├── typography.css
│   └── index.css
├── base/                 # Generic and element styles
│   ├── reset.css
│   ├── elements.css
│   └── index.css
├── layout/               # Layout objects
│   ├── container.css
│   ├── grid.css
│   └── index.css
├── utilities/            # Utility classes
│   ├── spacing.css
│   ├── display.css
│   └── index.css
└── index.css            # Main entry point

src/components/
└── [component]/
    ├── Component.jsx
    └── Component.module.css  # Component-specific styles
```

## Naming Conventions

- **BEM** for global classes: `.block__element--modifier`
- **CSS Modules** for components: Local scope by default
- **Utility classes**: `.u-margin-top-sm`, `.u-text-center`
- **State classes**: `.is-active`, `.has-error`

## Best Practices

1. Use CSS custom properties for theming
2. Prefer composition over inheritance
3. Keep specificity low
4. Use CSS Modules for component isolation
5. Document complex patterns
6. Mobile-first responsive design