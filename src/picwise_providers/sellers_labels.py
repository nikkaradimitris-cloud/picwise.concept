"""What some shops write in the maker's place for want of one (28/12/2026).

InStock UK writes "Perfume Shop S" on two thousand scents of a hundred makers: "burberry" and "lancome" alone showed the few of
another shop, a product shown alone said "Brand: Perfume Shop S", and the box of suggestions offered it. A seller's label is no
maker: the maker is then the house the title opens with, or none. Every other brand stays as its shop gives it.
"""
from __future__ import annotations

from functools import lru_cache

_LABELS = (
    "Perfume Shop S", "Grace Beauty", "The Fragrance Avenue", "BritishVita | Premium UK Vitamins & Wellness Supplements",
    "Net Bargains", "Best Home Gadgets", "My Store", "Contact Sales", "Printify", "More This Way",
)

# The houses of scents, as they write themselves; "as a title writes it > as the house does" where the two differ.
_HOUSES = """
Abercrombie & Fitch;Adidas;Adolfo Dominguez;Afnan;Agent Provocateur;Aigner;Ajmal;Al Haramain;Alexander McQueen;Alexandre J > Alexandre.J;Alfred Sung;Alyssa Ashley;
Amouage;Anna Sui;Annick Goutal;Antonio Banderas;Antonio Puig;Acqua di Parma;Aquolina;Aramis;Ariana Grande;Armaf;Armand Basi;Atelier Cologne;Avril Lavigne;Azzaro;
Baldessarini;Balenciaga;Balmain;Banana Republic;Benetton;Bentley;Betty Barclay;Beyonce > Beyoncé;Billie Eilish;Bond No 9 > Bond No. 9;Bottega Veneta;Boucheron;
Britney Spears;Bruno Banani;Burberry;Bvlgari;Bulgari > Bvlgari;By Kilian;Kilian > By Kilian;Byredo;Cacharel;Calvin Klein;Carolina Herrera;Cartier;Carven;Caron;
Celine Dion;Cerruti;Chanel;Chloe > Chloé;Chopard;Christian Dior > Dior;Dior;Christian Lacroix;Christina Aguilera;Clarins;Clinique;Coach;Comme Des Garcons > Comme des Garçons;
Costume National;Courreges > Courrèges;Creed;Cristiano Ronaldo;Cuba;David Beckham;Davidoff;Derek Lam;Diesel;Diptyque;DKNY;Dolce & Gabbana;Dolce Gabbana > Dolce & Gabbana;
Donna Karan;Dsquared2;Dunhill;Ed Hardy;Eight & Bob;Elie Saab;Elizabeth Arden;Elizabeth Taylor;Emanuel Ungaro;Ungaro > Emanuel Ungaro;Emporio Armani;Escada;Escentric Molecules;
Estee Lauder > Estée Lauder;Etat Libre D Orange > Etat Libre d'Orange;Etat Libre Dorange > Etat Libre d'Orange;Etro;Evaflor;Ferrari;Floris;Franck Olivier;Fred Hayman;
French Avenue;French Connection;FCUK;Gabriela Sabatini;Geoffrey Beene;Ghost;Gianfranco Ferre > Gianfranco Ferré;Giorgio Armani;Giorgio Beverly Hills;Givenchy;
Gloria Vanderbilt;Gres > Grès;Gucci;Guerlain;Guess;Guy Laroche;Halle Berry;Halston;Hermes > Hermès;Hollister;Houbigant;Hugo Boss;Iceberg;Initio;
Issey Miyake;Jacques Bogart;Jacques Fath;Jaguar;James Bond;Jean Louis Scherrer;Jean Patou;Jean Paul Gaultier;Jeanne Arthes;Jeanne Lanvin > Lanvin;Jennifer Lopez;
Jenny Glow;Jesus del Pozo;Jil Sander;Jimmy Choo;Jo Malone;John Galliano;John Richmond;John Varvatos;Joop;Jovan;Juicy Couture;Juliette Has a Gun;Karl Lagerfeld;
Kate Moss;Kate Spade;Katy Perry;Kenneth Cole;Kenzo;Kim Kardashian;Korloff;Kylie Minogue;L Occitane > L'Occitane;Loccitane > L'Occitane;La Perla;La Rive;Lacoste;
Lalique;Lambretta;Lancaster;Lancome > Lancôme;Lanman & Kemp;Lanvin;Lattafa;Laura Ashley;Laura Biagiotti;Laura Mercier;Linari;Liu Jo;Liz Claiborne;Loewe;Lolita Lempicka;
Louis Cardin;Lulu Guinness;Maison Alhambra;Maison Francis Kurkdjian;Maison Margiela;Mancera;Marc Jacobs;Marina de Bourbon;Mariah Carey;Masaki Matsushima;Mauboussin;
Maurer & Wirtz;Max Mara;Memo;Mercedes Benz > Mercedes-Benz;Mexx;Michael Kors;Milton Lloyd;Miller Harris;Missoni;Miu Miu;Molinard;Molton Brown;Moncler;Montale;Montana;
Mont Blanc > Montblanc;Montblanc;Morgan;Moschino;Thierry Mugler > Mugler;Mugler;Naomi Campbell;Narciso Rodriguez;Nasomatto;Nautica;Nicki Minaj;Nina Ricci;One Direction;
Ormonde Jayne;Orto Parisi;Oscar de la Renta;Paco Rabanne;Rabanne > Paco Rabanne;Paloma Picasso;Parfums de Marly;Parfums Gres > Grès;Paris Hilton;Paul Smith;Penhaligons > Penhaligon's;
Pepe Jeans;Perry Ellis;Philipp Plein;Philosophy;Pierre Balmain > Balmain;Pierre Cardin;Playboy;Police;Prada;Ralph Lauren;Rasasi;Reebok;Replay;Revlon;Rihanna;Roberto Cavalli;
Robert Piguet;Rochas;Roger & Gallet;Roger Gallet > Roger & Gallet;Roja;Salvador Dali > Salvador Dalí;Salvatore Ferragamo;Sarah Jessica Parker;Sean John;Serge Lutens;Shakira;Shiseido;Sisley;Sol de Janeiro;
Stella McCartney;Superdry;Swarovski;Swiss Arabian;Swiss Army;Taylor of London;Taylor Swift;Ted Baker;Ted Lapidus;Tiffany & Co;Tiffany > Tiffany & Co;Tiziana Terenzi;Tom Ford;
Tom Tailor;Tommy Hilfiger;Tous;Trussardi;Ulric de Varens;Valentino;Van Cleef & Arpels;Vera Wang;Versace;Victorias Secret > Victoria's Secret;Victorinox;Viktor & Rolf;Viktor Rolf > Viktor & Rolf;
Vince Camuto;Vivienne Westwood;Woods of Windsor;Worth;Xerjoff;Yardley;Yves Rocher;Yves Saint Laurent;YSL > Yves Saint Laurent;Zadig & Voltaire;Zadig Voltaire > Zadig & Voltaire
"""


@lru_cache(maxsize=1)
def _houses() -> dict[str, dict[str, str]]:
    """The houses by the first word of their name: `plain` name to the name as the house writes it."""
    from .brand_list import plain

    by_first: dict[str, dict[str, str]] = {}
    for line in " ".join(_HOUSES.split()).split(";"):
        written, _sign, shown = (part.strip() for part in line.partition(" > "))
        name = plain(written)
        if name:
            by_first.setdefault(name.split()[0], {})[name] = shown or written
    return by_first


def houses_of_scents() -> dict[str, str]:
    """The houses of scents: `plain` name to the name as the house writes it."""
    return {name: shown for named in _houses().values() for name, shown in named.items()}


@lru_cache(maxsize=1)
def _label_keys() -> frozenset[str]:
    # Here, not above: the list of brands reads the rows this module mends.
    from .brand_list import brand_key

    return frozenset(brand_key(name) for name in _LABELS)


# Asked of every row of the feeds, of tens of thousands of brands.
@lru_cache(maxsize=65536)
def _is_a_label(brand: str) -> bool:
    from .brand_list import brand_key

    return brand_key(brand) in _label_keys()


def maker_not_seller(title: str, brand: str) -> str:
    """A row's maker: `brand` as the shop gives it, or, where that is a seller's label, the house its title opens with ("" for
    none). The longest name first: "Giorgio Beverly Hills" is not Giorgio Armani's."""
    if not brand or not _is_a_label(brand):
        return brand
    from .brand_list import plain

    said = plain(title)
    names = _houses().get(said.split(" ", 1)[0], {})
    found = max((name for name in names if (said + " ").startswith(name + " ")), key=len, default="")
    return names.get(found, "")
