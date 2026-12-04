from __future__ import annotations

# No tailwind-merge: a base must never set a property its variants or sizes also set.
UI_REGISTRY: dict[str, dict[str, object]] = {
    "button": {
        "base": "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-md text-sm font-medium tracking-wide transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:pointer-events-none disabled:opacity-50",
        "variants": {
            "default": "bg-primary text-primary-foreground hover:bg-primary/90",
            "destructive": "bg-destructive text-destructive-foreground hover:bg-destructive/90",
            "outline": "border border-input bg-background text-foreground hover:bg-accent hover:text-accent-foreground",
            "secondary": "bg-secondary text-secondary-foreground hover:bg-secondary/80",
            "ghost": "text-foreground hover:bg-accent hover:text-accent-foreground",
            "link": "text-primary underline-offset-4 hover:underline",
            # The design system has no destructive outline; Delete must match the weight of the outline Edit beside it.
            "destructive-outline": "border border-destructive/40 bg-background text-destructive hover:bg-destructive hover:text-destructive-foreground",
            "ghost-destructive": "text-destructive hover:bg-destructive/10 hover:text-destructive",
            "ghost-muted": "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
        },
        "sizes": {
            "size-default": "h-10 px-4 py-2",
            "size-sm": "h-9 px-3",
            "size-xs": "h-8 px-2.5 text-xs",
            "size-lg": "h-11 px-8",
            "size-icon": "h-9 w-9 shrink-0",
            "size-icon-sm": "h-8 w-8 shrink-0",
            "size-icon-xs": "h-7 w-7 shrink-0",
        },
    },
    "input": {
        "base": "flex w-full rounded-md border border-input bg-background text-sm text-foreground ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50",
        "sizes": {
            "size-default": "h-10 px-3 py-2",
            "size-sm": "h-9 px-2",
        },
        "parts": {
            "bare": "flex h-10 w-full bg-transparent p-0 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50",
        },
    },
    "textarea": {
        "base": "flex w-full rounded-md border border-input bg-background text-sm text-foreground ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50",
        "sizes": {"size-default": "min-h-[80px] px-3 py-2"},
    },
    # Native, not Radix: a custom listbox does not post with a plain form submit, and forms must work without JS.
    "select": {
        "base": "flex w-full items-center rounded-md border border-input bg-background text-sm text-foreground ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50",
        "sizes": {
            "size-default": "h-10 px-3 py-2",
            "size-sm": "h-9 px-2",
            "size-auto": "h-auto px-3 py-2",
        },
        "parts": {
            # w-auto so the browser measures the options; w-full clipped the widest one.
            "cell": "flex h-9 w-auto max-w-full items-center rounded-md border border-input bg-background px-2 text-sm text-foreground ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50",
            "cell-multi": "flex h-auto w-auto max-w-full items-center rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50",
        },
    },
    "label": {
        "base": "block text-sm font-medium leading-none text-foreground peer-disabled:cursor-not-allowed peer-disabled:opacity-70",
    },
    # appearance-none, or a native checkbox ignores border, radius and background.
    "checkbox": {
        "base": "ui-checkbox peer size-4 shrink-0 appearance-none rounded-[4px] border border-input bg-background shadow-sm outline-none transition-shadow checked:border-primary checked:bg-primary focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:cursor-not-allowed disabled:opacity-50",
    },
    "radio": {
        "base": "h-4 w-4 shrink-0 border-input bg-background accent-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-50",
    },
    # A native checkbox, so it toggles without JS; track and thumb are siblings because `peer` is a sibling combinator.
    "switch": {
        "base": "relative inline-flex shrink-0 cursor-pointer items-center",
        "parts": {
            "input": "peer sr-only",
            "track": "h-5 w-9 rounded-full border-2 border-transparent bg-input transition-colors peer-checked:bg-primary peer-focus-visible:ring-2 peer-focus-visible:ring-ring peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-background peer-disabled:cursor-not-allowed peer-disabled:opacity-50",
            "thumb": "pointer-events-none absolute left-0.5 block h-4 w-4 rounded-full bg-background shadow-lg ring-0 transition-transform peer-checked:translate-x-4",
        },
    },
    "badge": {
        "base": "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none",
        "variants": {
            "default": "border-transparent bg-primary text-primary-foreground",
            "secondary": "border-transparent bg-secondary text-secondary-foreground",
            "destructive": "border-transparent bg-destructive text-destructive-foreground",
            "outline": "border-border text-foreground",
            "success": "border-transparent bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300",
            "warning": "border-transparent bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300",
            "danger": "border-transparent bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300",
        },
    },
    "card": {
        "base": "rounded-lg border border-border bg-card text-card-foreground shadow-sm",
        "parts": {
            "header": "flex flex-col gap-1.5 p-6",
            "title": "text-sm font-medium leading-none tracking-tight text-muted-foreground",
            "description": "text-sm text-muted-foreground",
            "content": "p-6 pt-0",
            "footer": "flex items-center p-6 pt-0",
        },
    },
    # No social buttons, sign-up or password reset: the framework has no route behind them.
    "login": {
        "parts": {
            "page": "flex min-h-svh flex-col items-center justify-center bg-muted p-6 md:p-10",
            "container": "flex w-full max-w-sm flex-col gap-6 md:max-w-3xl",
            "grid": "grid p-0 md:grid-cols-2",
            "form": "p-6 md:p-8",
            "stack": "flex flex-col gap-6",
            "heading": "flex flex-col items-center text-center",
            "title": "text-2xl font-bold",
            "subtitle": "text-balance text-muted-foreground",
            "group": "grid gap-2",
            # Without the reference block's photograph, a plain bg-muted made the card read as half-width.
            "aside": "relative hidden border-l border-border bg-gradient-to-br from-chart-1/20 via-chart-6/10 to-chart-3/20 md:block",
            "panel": "absolute inset-0 flex flex-col items-center justify-center gap-3 p-8 text-center",
            "logo": "h-12 w-auto opacity-80",
            "brand": "text-xl font-semibold text-foreground",
        },
    },
    "error": {
        "parts": {
            "page": "flex min-h-svh flex-col items-center justify-center bg-muted p-6 md:p-10",
            "card": "flex w-full max-w-md flex-col items-center gap-3 rounded-lg border border-border bg-card p-8 text-center text-card-foreground shadow-sm",
            "status": "text-5xl font-bold tracking-tight text-muted-foreground/40",
            "title": "text-xl font-semibold",
            "message": "text-balance text-sm text-muted-foreground",
        },
    },
    # A scrollbar cannot be expressed as Tailwind utilities, so theme.html restyles it.
    "scroll-area": {
        "parts": {
            "x": "ui-scroll-area block max-w-xs overflow-x-auto overflow-y-hidden whitespace-nowrap",
            "y": "ui-scroll-area block max-h-40 overflow-y-auto overflow-x-hidden",
        },
    },
    "image": {
        "parts": {
            "thumb": "inline-block size-8 shrink-0 rounded-md border border-border object-cover align-middle",
            "fallback": "inline-flex size-8 shrink-0 items-center justify-center rounded-md border border-border bg-muted text-muted-foreground align-middle",
        },
    },
    "alert": {
        "base": "relative w-full rounded-lg border p-4",
        "variants": {
            "default": "border-border bg-card text-card-foreground",
            "destructive": "border-destructive/50 bg-destructive/10 text-destructive dark:border-destructive",
        },
        "parts": {
            "title": "mb-1 text-sm font-medium leading-none tracking-tight",
            "description": "text-sm opacity-90",
        },
    },
    "separator": {
        "base": "shrink-0 bg-border",
        "variants": {
            "horizontal": "h-px w-full",
            "vertical": "h-full w-px",
        },
    },
    "skeleton": {"base": "animate-pulse rounded-md bg-muted"},
    "avatar": {
        "base": "relative flex h-9 w-9 shrink-0 overflow-hidden rounded-full bg-muted",
        "parts": {
            "image": "aspect-square h-full w-full object-cover",
            "fallback": "flex h-full w-full items-center justify-center bg-muted text-xs font-medium text-muted-foreground",
        },
    },
    "text": {
        "parts": {
            "muted": "text-sm text-muted-foreground",
            "muted-xs": "text-xs text-muted-foreground",
            "empty": "text-sm text-muted-foreground",
            "placeholder": "text-muted-foreground",
            "heading": "text-sm font-semibold text-foreground",
            "label-caps": "text-xs font-semibold uppercase tracking-wide text-muted-foreground",
            "metric": "text-3xl font-semibold text-foreground",
            "link": "text-primary underline-offset-4 hover:underline",
            "error": "text-xs font-medium text-destructive",
        },
    },
    "dialog": {
        "parts": {
            "overlay": "fixed inset-0 bg-black/80",
            "container": "fixed inset-0 flex items-center justify-center p-4",
            "content": "relative w-full max-w-lg rounded-lg border border-border bg-background p-6 text-foreground shadow-lg",
            "content-sm": "relative w-full max-w-sm rounded-lg border border-border bg-background p-6 text-foreground shadow-lg",
            "title": "text-base font-semibold leading-none tracking-tight text-foreground",
            "description": "mt-2 text-sm text-muted-foreground",
            "footer": "mt-5 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end",
        },
    },
    "dropdown": {
        "parts": {
            "content": "z-50 min-w-[10rem] overflow-hidden rounded-md border border-border bg-popover p-1 text-popover-foreground shadow-md",
            "item": "relative flex w-full cursor-pointer select-none items-center gap-2 rounded-sm px-2 py-1.5 text-left text-sm outline-none transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:bg-accent focus-visible:outline-none",
            "label": "px-2 py-1.5 text-xs font-semibold text-muted-foreground",
            "separator": "-mx-1 my-1 h-px bg-muted",
        },
    },
    "popover": {
        "parts": {
            "content": "z-50 w-72 rounded-md border border-border bg-popover p-4 text-popover-foreground shadow-md outline-none",
        },
    },
    "tooltip": {
        "parts": {
            "content": "z-50 overflow-hidden rounded-md bg-primary px-2.5 py-1.5 text-xs font-medium text-primary-foreground shadow-md",
        },
    },
    "toast": {
        "parts": {
            # pointer-events-none: the empty viewport would otherwise swallow clicks on the sticky Save bar.
            "list": (
                "pointer-events-none fixed inset-x-0 bottom-0 z-[100] flex flex-col "
                "gap-[14px] p-4 sm:inset-x-auto sm:right-0 sm:bottom-0 sm:w-[420px] sm:p-8"
            ),
            "root": (
                "pointer-events-auto group relative flex w-full items-center gap-1.5 "
                "rounded-lg border border-border bg-background p-4 text-foreground shadow-lg"
            ),
            "icon": "flex size-4 shrink-0 items-center justify-center",
            "title": "text-[13px] font-medium leading-tight",
            "description": "mt-1 text-[13px] leading-snug text-muted-foreground",
            "close": (
                "absolute left-0 top-0 flex size-5 -translate-x-1/3 -translate-y-1/3 items-center "
                "justify-center rounded-full border border-border bg-background text-foreground/60 "
                "opacity-0 transition-opacity hover:text-foreground focus:opacity-100 focus:outline-none "
                "focus-visible:ring-2 focus-visible:ring-ring group-hover:opacity-100"
            ),
        },
    },
    "sheet": {
        "parts": {
            "overlay": "fixed inset-0 z-40 bg-black/60",
            # No background or width: competing bg-*/w-* utilities resolve by Tailwind's output order, not intent.
            "content": "fixed z-50 shadow-lg transition-transform duration-300 ease-in-out",
            "panel": "bg-background",
            "side-left": "inset-y-0 left-0 h-full border-r border-border",
            "side-right": "inset-y-0 right-0 h-full border-l border-border",
            "width-panel": "w-72",
        },
    },
    # No --sidebar-* scale: its Zinc values are within a hair of card/accent/border.
    "sidebar": {
        "base": (
            "flex h-full shrink-0 flex-col border-r border-border bg-card "
            "transition-[width] duration-200 ease-linear"
        ),
        "parts": {
            "expanded": "w-64",
            # p-2 either side of a size-8 icon, so the icon column does not shift during the transition.
            "collapsed": "w-12",
            "header": "flex flex-col gap-2 p-2",
            "content": "flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto overflow-x-hidden p-2",
            "footer": "flex flex-col gap-2 border-t border-border p-2",
            "group": "flex w-full min-w-0 flex-col",
            "group-label": (
                "flex h-8 shrink-0 items-center rounded-md px-2 text-xs "
                "font-medium text-muted-foreground/70"
            ),
            "menu": "flex w-full min-w-0 flex-col gap-1",
            "menu-sub": "mx-3.5 flex min-w-0 flex-col gap-1 border-l border-border px-2.5 py-0.5",
            "rail": (
                "absolute inset-y-0 -right-2 z-20 hidden w-4 cursor-w-resize md:block "
                "after:absolute after:inset-y-0 after:left-1/2 after:w-px "
                "after:transition-colors hover:after:bg-border"
            ),
            "inset": "relative flex min-h-0 min-w-0 flex-1 flex-col bg-background",
            "topbar": "flex h-16 shrink-0 items-center gap-2 border-b border-border px-4",
        },
    },
    # p-2 plus a size-4 icon is exactly the collapsed width, so only the label clips during the animation.
    "nav-item": {
        "base": "flex w-full items-center gap-2 overflow-hidden rounded-md p-2 text-left text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
        "variants": {
            "active": "bg-accent font-medium text-accent-foreground",
            "inactive": "text-muted-foreground hover:bg-accent/60 hover:text-accent-foreground",
        },
        "sizes": {
            "size-default": "h-8",
            "size-lg": "h-12",
        },
    },
    "tabs": {
        "parts": {
            "list": "inline-flex h-9 items-center justify-center gap-1 rounded-lg bg-muted p-1 text-muted-foreground",
            "trigger": "inline-flex items-center justify-center whitespace-nowrap rounded-md px-3 py-1 text-sm font-medium ring-offset-background transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50",
            "trigger-on": "bg-background text-foreground shadow-sm",
            "trigger-off": "text-muted-foreground hover:text-foreground",
            # A pill row would fight the card it sits inside.
            "underline-list": "mb-3 flex gap-1 border-b border-border",
            "underline-trigger": "-mb-px border-b-2 px-3 py-1.5 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            "underline-trigger-on": "border-primary text-foreground",
            "underline-trigger-off": "border-transparent text-muted-foreground hover:text-foreground",
        },
    },
    "accordion": {
        "parts": {
            "item": "border-b border-border",
            "trigger": "flex w-full flex-1 items-center justify-between gap-3 py-3 text-sm font-medium text-foreground transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            "content": "overflow-hidden pb-3 text-sm text-muted-foreground",
            "chevron": "shrink-0 transition-transform duration-200",
        },
    },
    "breadcrumb": {
        "base": "flex flex-wrap items-center gap-1.5 text-sm text-muted-foreground",
        "parts": {
            "item": "flex items-center gap-1.5",
            "link": "rounded transition-colors hover:text-foreground",
            "page": "cursor-default font-semibold text-foreground",
            "plain": "cursor-default",
            "separator": "text-border",
        },
    },
    # lg, not sm: the content area shrinks at md when the sidebar becomes a static column.
    "toolbar": {
        "base": "flex flex-col gap-2 lg:flex-row lg:items-center lg:justify-between",
        "parts": {
            # Each control fills its line itself: stretch cannot reach buttons wrapped in a form or div.
            "filters": "flex flex-1 flex-col gap-2 lg:flex-row lg:flex-wrap lg:items-center",
            "actions": "flex flex-col gap-2 lg:flex-row lg:items-center",
            "item": "w-full lg:w-auto",
            # Centred content in a full-width bar reads as floating.
            "item-label": "flex-1 text-left lg:flex-none",
            "item-icon": "order-last lg:order-none",
        },
    },
    "filter-panel": {
        "parts": {
            "header": "flex items-center justify-between gap-2 border-b border-border px-4 py-3",
            "title": "text-sm font-semibold text-foreground",
            "body": "flex-1 space-y-5 overflow-y-auto px-4 py-4",
            "group-label": (
                "mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground"
            ),
            "choice": (
                "flex items-center gap-2 rounded-md px-2 py-1.5 text-sm transition-colors "
                "hover:bg-accent hover:text-accent-foreground"
            ),
            "choice-active": "bg-accent font-medium text-accent-foreground",
            "choice-inactive": "text-muted-foreground",
            "footer": "border-t border-border px-4 py-3",
            "count": "rounded-sm px-1 font-mono text-xs font-normal",
            "form": "mt-2 space-y-2 border-t border-border px-3 pt-3",
            "form-row": "flex items-center gap-2",
            "form-label": "w-10 shrink-0 text-xs text-muted-foreground",
            "form-input": "h-8 flex-1 text-sm",
        },
    },
    "pagination": {
        "base": "flex flex-col items-center gap-3 sm:flex-row sm:justify-between",
        "parts": {
            "list": "flex h-9 items-center divide-x divide-border overflow-hidden rounded-md border border-border bg-card text-sm leading-tight text-muted-foreground",
            "link": "relative inline-flex h-full items-center px-3 transition-colors hover:bg-accent hover:text-accent-foreground",
            "disabled": "pointer-events-none text-muted-foreground/40",
            "current": "hidden h-full items-center px-3 font-medium text-foreground sm:flex",
            "selection": "flex-1 text-sm text-muted-foreground",
            "controls": "flex items-center gap-4 lg:gap-8",
            "rows-per-page": "flex items-center gap-2 text-sm font-medium",
            # A floor, not a fixed width: a translated "Page 1 of 8" is wider than 100px in most languages.
            "page-indicator": (
                "flex min-w-[100px] items-center justify-center whitespace-nowrap "
                "text-sm font-medium"
            ),
            "jumps": "flex items-center gap-2",
            "jump-edge": "hidden h-8 w-8 p-0 lg:flex",
            "jump": "h-8 w-8 p-0",
        },
    },
    "table": {
        "base": "w-full min-w-full caption-bottom text-sm",
        "parts": {
            "wrapper": "overflow-hidden rounded-lg border border-border bg-card",
            "scroll": "overflow-x-auto",
            # Inside a parent page, many child rows scroll in place rather than stretch the page.
            "inline-scroll": "ui-scroll-area max-h-80 overflow-y-auto overflow-x-auto",
            "select-all": "flex flex-wrap items-center justify-center gap-2 border-b border-border bg-muted/40 px-4 py-2 text-center text-sm text-muted-foreground",
            "select-all-action": "font-medium text-foreground underline underline-offset-2 hover:no-underline",
            "head": "[&_tr]:border-b [&_tr]:border-border",
            "th": "px-4 py-2.5 text-left align-middle font-medium whitespace-nowrap text-muted-foreground",
            "body": "divide-y divide-border",
            "row": "text-foreground transition-colors hover:bg-muted/50 has-[.row-checkbox:checked]:bg-muted",
            "cell": "px-4 py-2.5 align-middle text-sm whitespace-nowrap",
            "empty": "px-4 py-6 text-sm text-muted-foreground",
            "th-compact": "px-3 py-2 text-left text-xs font-medium whitespace-nowrap text-muted-foreground",
            "cell-compact": "px-3 py-2 align-middle whitespace-nowrap",
        },
    },
    "field": {
        "base": "mb-4",
        "parts": {
            "label": "block text-sm font-medium leading-none text-foreground",
            "required": "ml-0.5 text-destructive",
            "control": "mt-1.5",
            "description": "mt-1.5 text-xs text-muted-foreground",
            "message": "mt-1.5 text-xs font-medium text-destructive",
            # items-start: with a description, centring leaves the toggle sitting low.
            "row": "flex items-start gap-2",
            "row-text": "min-w-0",
            "row-label": "leading-5",
            # Not input-shaped: a disabled-looking box invites clicking.
            "readonly": "py-1.5 text-sm text-foreground",
        },
    },
    "combobox": {
        "base": "relative",
        "parts": {
            "trigger": "flex items-center gap-2 rounded-md border border-input bg-background px-3 ring-offset-background focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-2",
            "content": "ui-scroll-area absolute z-50 mt-1 max-h-[280px] w-full overflow-y-auto rounded-md border border-border bg-popover py-1 text-sm text-popover-foreground shadow-md",
            "item": "relative flex cursor-pointer select-none items-center rounded-sm px-3 py-1.5 text-popover-foreground transition-colors hover:bg-accent hover:text-accent-foreground",
            # Passed to classList.add(), so it must stay a single space-free class.
            "item-active": "bg-accent",
            "empty": "px-3 py-1.5 text-muted-foreground",
            "icon": "w-4 h-4 shrink-0 text-muted-foreground",
        },
    },
    "multi-select": {
        "parts": {
            # Matches the Select's h-10 so an empty field lines up with its neighbours.
            "trigger": "min-h-10 justify-between gap-2 text-left",
            "values": "flex flex-1 flex-wrap items-center gap-1",
            "chip": "gap-1 py-0.5 pr-1 pl-2 font-normal",
            # Not a <button>: the chip lives inside the trigger button, and buttons cannot nest.
            "chip-remove": "rounded-sm p-0.5 transition-colors hover:bg-background/60",
            "search": "flex items-center gap-2 border-b border-border px-3",
            "list": "max-h-56 overflow-y-auto py-1",
        },
    },
    "calendar": {
        "base": "w-auto p-3",
        "parts": {
            "header": "flex items-center justify-between gap-2 pb-2",
            "caption": "text-sm font-medium text-foreground",
            "nav": "inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            "grid": "w-full border-collapse",
            "weekday": "h-8 w-8 p-0 text-center text-[0.7rem] font-normal text-muted-foreground",
            "day": "h-8 w-8 rounded-md p-0 text-center text-sm font-normal text-foreground transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
            "day-selected": "bg-primary text-primary-foreground hover:bg-primary hover:text-primary-foreground",
            "day-today": "border border-border font-semibold",
            "day-outside": "text-muted-foreground/50",
        },
    },
    "slider": {
        "base": "relative flex w-full touch-none select-none items-center",
        "parts": {
            "track": "h-2 w-full cursor-pointer appearance-none rounded-full bg-secondary accent-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-50",
            "output": "w-12 shrink-0 text-right text-sm tabular-nums text-muted-foreground",
        },
    },
    "widget": {
        "base": "rounded-lg border border-border bg-card p-4 text-card-foreground shadow-sm sm:p-6",
        "parts": {
            "header": "mb-3 flex items-center gap-3",
            "icon": "inline-flex shrink-0 items-center justify-center rounded-lg bg-muted p-2 text-foreground",
            "title": "text-sm font-medium text-muted-foreground",
            # A card growing with its content drags every card in its grid row to the same height.
            "body": "ui-scroll-area max-h-80 overflow-y-auto overflow-x-hidden",
            "span-lg": "sm:col-span-2 xl:col-span-3",
            "span-full": "sm:col-span-2 xl:col-span-3",
            "bar-track": "h-2 w-full rounded-full bg-muted",
            "bar-fill": "h-2 rounded-full bg-primary",
        },
    },
    "fieldset": {
        "base": "mb-6 last:mb-0 rounded-lg border border-border bg-muted/20",
        "parts": {
            "trigger": "flex w-full items-center justify-between gap-2 rounded-t-lg px-4 py-3 text-left transition-colors hover:bg-muted/40",
            "title": "text-sm font-semibold text-foreground",
            "description": "px-4 pb-2 text-sm text-muted-foreground",
            "body": "border-t border-border p-4",
            "icon": "size-4 shrink-0 text-muted-foreground transition-transform",
        },
    },
    "history": {
        "base": "mt-6 rounded-lg border border-border bg-card",
        "parts": {
            "title": "border-b border-border px-4 py-2.5 text-sm font-semibold text-foreground",
            "row": "flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5 px-4 py-2 text-sm",
            "when": "text-muted-foreground tabular-nums",
            "who": "font-medium text-foreground",
            "what": "text-muted-foreground",
            "empty": "px-4 py-3 text-sm text-muted-foreground",
        },
    },
    "panel": {
        "base": "rounded-lg border border-border bg-card p-4 text-card-foreground",
        "parts": {
            "dashed": "rounded-lg border border-dashed border-border bg-muted/40 p-4 text-sm text-muted-foreground",
            "form": "w-full rounded-lg border border-border bg-card p-7 text-card-foreground shadow-sm",
            "body": "ui-scroll-area max-h-80 overflow-y-auto overflow-x-hidden",
        },
    },
    "page": {
        # min-h-full, not h-full, so a long record grows past the viewport instead of clipping.
        "base": "flex min-h-full flex-col",
        "parts": {
            # my-auto centres when it fits and scrolls when it doesn't, with no media query.
            "body": "mx-auto my-auto w-full max-w-xl space-y-4",
            # A tabular inline squeezed into max-w-xl clipped its row actions.
            "body-wide": "mx-auto my-auto w-full max-w-5xl space-y-4",
            # Sticky, not fixed: it reserves its own space, so it needs no sidebar offset or bottom padding.
            "actions": (
                "sticky bottom-0 z-10 -mx-4 -mb-4 mt-4 border-t border-border "
                "bg-background/95 px-4 py-3 backdrop-blur"
            ),
            # flex-col-reverse below sm so Delete is never the button under the thumb.
            "actions-inner": (
                "mx-auto flex w-full max-w-xl flex-col-reverse gap-2 "
                "sm:flex-row sm:items-center"
            ),
            # Matched to body-wide so the bar lines up with the card above it.
            "actions-inner-wide": (
                "mx-auto flex w-full max-w-5xl flex-col-reverse gap-2 "
                "sm:flex-row sm:items-center"
            ),
            "actions-primary": "flex min-w-0 flex-col gap-2 sm:ml-auto sm:flex-row sm:flex-wrap sm:justify-end",
        },
    },
}


class UnknownUIVariant(KeyError):
    # Raises rather than resolving to an empty string, so a typo surfaces in the render tests.
    pass


def _group(component: str, name: str) -> dict[str, str]:
    return UI_REGISTRY[component].get(name, {})  # type: ignore[return-value]


def ui(component: str, *modifiers: str) -> str:
    if component not in UI_REGISTRY:
        known = ", ".join(sorted(UI_REGISTRY))
        raise UnknownUIVariant(f"unknown ui component {component!r} (known: {known})")

    variants = _group(component, "variants")
    sizes = _group(component, "sizes")
    parts = _group(component, "parts")

    if len(modifiers) == 1 and modifiers[0] in parts:
        return parts[modifiers[0]]

    base = UI_REGISTRY[component].get("base", "")
    resolved: list[str] = [base] if base else []

    has_size = any(m.startswith("size-") for m in modifiers)
    has_variant = any(not m.startswith("size-") for m in modifiers)
    if not has_variant and "default" in variants:
        resolved.append(variants["default"])
    if not has_size and "size-default" in sizes:
        resolved.append(sizes["size-default"])

    for modifier in modifiers:
        if modifier in variants:
            resolved.append(variants[modifier])
        elif modifier in sizes:
            resolved.append(sizes[modifier])
        elif modifier in parts:
            raise UnknownUIVariant(
                f"ui {component!r} part {modifier!r} cannot be combined with other "
                "modifiers (a part replaces the base; request it on its own)"
            )
        else:
            known = ", ".join(sorted({**variants, **sizes, **parts}))
            raise UnknownUIVariant(
                f"ui component {component!r} has no modifier {modifier!r} (known: {known})"
            )

    return " ".join(p for p in resolved if p)
