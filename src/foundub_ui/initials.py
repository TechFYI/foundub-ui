"""A person's initials, the one rule of `templates/cotton/avatar.html`: the first
letters of the first and the last word of the name (#2028). So Tiago da Silva
Patricio is TP on every screen, never TD from his first name and the first word
of his last name. One word gives one letter, no name gives ''."""


def initials_of(*names: object) -> str:
    """`initials_of('Tiago da Silva Patricio')` or `initials_of(first, last)`."""
    words = ' '.join(str(n or '') for n in names).split()
    if not words:
        return ''
    return (words[0][:1] + (words[-1][:1] if len(words) > 1 else '')).upper()
