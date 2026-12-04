import re

import pytest

from polyadmin.ui import UI_REGISTRY, UnknownUIVariant, ui


def test_fills_in_both_default_axes():
    classes = ui("button")
    assert "inline-flex" in classes
    assert "bg-primary" in classes
    assert "h-10 px-4 py-2" in classes


def test_explicit_variant_suppresses_default_variant():
    classes = ui("button", "outline")
    assert "border border-input" in classes
    assert "bg-primary text-primary-foreground" not in classes
    assert "h-10" in classes


def test_explicit_size_suppresses_default_size():
    classes = ui("button", "ghost", "size-icon-sm")
    assert "h-8 w-8" in classes
    assert "h-10 px-4" not in classes


@pytest.mark.parametrize("args", [("buton",), ("button", "outlined")])
def test_rejects_unknown_component_and_modifier(args):
    with pytest.raises(UnknownUIVariant):
        ui(*args)


def test_has_no_stray_whitespace():
    # Most "size-default" entries are empty, so the join must not emit a double space.
    classes = ui("input")
    assert "  " not in classes
    assert classes == classes.strip()


def _group(component, name):
    return UI_REGISTRY[component].get(name, {})


@pytest.mark.parametrize("component", sorted(UI_REGISTRY))
def test_structural_invariants(component):
    spec = UI_REGISTRY[component]
    base = spec.get("base", "")
    variants, sizes, parts = (_group(component, g) for g in ("variants", "sizes", "parts"))

    assert base or parts, f"{component} has neither a base nor any parts"
    if sizes:
        assert "size-default" in sizes, f"{component} has sizes but no 'size-default'"
    for name in sizes:
        assert name.startswith("size-"), f"{component} size {name!r} must be prefixed 'size-'"
    for name in (*variants, *parts):
        assert not name.startswith("size-"), f"{component} {name!r} must not be prefixed 'size-'"
    assert not (set(parts) & set(variants)), f"{component} declares a name as both part and variant"


def _tailwind_property(cls):
    if ":" in cls:
        return None
    for prefix, prop in (
        ("h-", "height"),
        ("w-", "width"),
        ("bg-", "background"),
        ("px-", "padding-x"),
        ("py-", "padding-y"),
        ("p-", "padding"),
    ):
        if cls.startswith(prefix):
            return prop
    return None


def _properties_of(classes):
    return {
        prop: cls
        for cls in classes.split()
        if (prop := _tailwind_property(cls)) is not None
    }


@pytest.mark.parametrize("component", sorted(UI_REGISTRY))
def test_base_does_not_fight_its_variants(component):
    base_props = _properties_of(UI_REGISTRY[component].get("base", ""))
    for kind in ("variants", "sizes"):
        for name, classes in _group(component, kind).items():
            for prop, cls in _properties_of(classes).items():
                assert prop not in base_props, (
                    f"ui({component!r}) base sets {prop} via {base_props[prop]!r}, but "
                    f"{kind[:-1]} {name!r} also sets it via {cls!r} -- move it out of the base"
                )


def test_parts_are_usable_from_classlist():
    # classList.add throws on a value containing a space.
    assert " " not in ui("combobox", "item-active")


def test_rejects_part_combined_with_other_modifiers():
    with pytest.raises(UnknownUIVariant):
        ui("card", "title", "outline")


def test_part_resolves_without_the_base():
    th = ui("table", "th")
    assert "caption-bottom" not in th
    assert "w-full" not in th


LITERAL_PALETTE = re.compile(
    r"(?:^|[\s:])(?:[a-z-]+-)?(?:neutral|gray|slate|zinc|stone)-\d+"
    r"|\bbg-white\b|\btext-black\b"
)


@pytest.mark.parametrize("component", sorted(UI_REGISTRY))
def test_uses_theme_tokens_not_literal_palette(component):
    spec = UI_REGISTRY[component]
    checked = [("base", spec.get("base", ""))]
    for kind in ("variants", "sizes", "parts"):
        checked.extend(_group(component, kind).items())
    for modifier, classes in checked:
        match = LITERAL_PALETTE.search(classes)
        assert match is None, (
            f"ui({component!r}, {modifier!r}) uses the literal palette "
            f"{match.group().strip()!r}: {classes}"
        )


def test_registry_matches_the_go_implementation_key_for_key():
    expected_components = {
        "button", "input", "textarea", "select", "label", "checkbox",
        "radio", "switch", "badge", "card", "alert", "separator",
        "skeleton", "avatar", "text",
        "dialog", "dropdown", "popover", "tooltip", "toast", "sheet",
        "sidebar", "nav-item", "tabs", "accordion", "breadcrumb",
        "pagination", "table",
        "field", "combobox", "calendar", "slider", "multi-select",
        "widget", "panel", "page", "toolbar", "filter-panel",
        "fieldset",
        "history",
        "login",
        "error",
        "scroll-area",
        "image",
    }
    assert set(UI_REGISTRY) == expected_components
