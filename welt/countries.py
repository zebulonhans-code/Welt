"""Stammdaten der 195 Länder (193 UN-Mitglieder plus Vatikanstadt und Palästina).

Die Werte für Militär und Wirtschaft sind keine echten Daten. Sie werden beim
Erzeugen der Welt zufällig (aber reproduzierbar über den Seed) gewürfelt. Nur
die Liste der Atommächte und der Großmächte gibt den Würfen eine grobe Richtung.
"""

AFRIKA = [
    "Ägypten", "Algerien", "Angola", "Äquatorialguinea", "Äthiopien", "Benin",
    "Botsuana", "Burkina Faso", "Burundi", "Dschibuti", "Elfenbeinküste",
    "Eritrea", "Eswatini", "Gabun", "Gambia", "Ghana", "Guinea", "Guinea-Bissau",
    "Kamerun", "Kap Verde", "Kenia", "Komoren", "Demokratische Republik Kongo",
    "Republik Kongo", "Lesotho", "Liberia", "Libyen", "Madagaskar", "Malawi",
    "Mali", "Marokko", "Mauretanien", "Mauritius", "Mosambik", "Namibia",
    "Niger", "Nigeria", "Ruanda", "Sambia", "São Tomé und Príncipe", "Senegal",
    "Seychellen", "Sierra Leone", "Simbabwe", "Somalia", "Südafrika", "Sudan",
    "Südsudan", "Tansania", "Togo", "Tschad", "Tunesien", "Uganda",
    "Zentralafrikanische Republik",
]

AMERIKA = [
    "Antigua und Barbuda", "Argentinien", "Bahamas", "Barbados", "Belize",
    "Bolivien", "Brasilien", "Chile", "Costa Rica", "Dominica",
    "Dominikanische Republik", "Ecuador", "El Salvador", "Grenada", "Guatemala",
    "Guyana", "Haiti", "Honduras", "Jamaika", "Kanada", "Kolumbien", "Kuba",
    "Mexiko", "Nicaragua", "Panama", "Paraguay", "Peru", "St. Kitts und Nevis",
    "St. Lucia", "St. Vincent und die Grenadinen", "Suriname",
    "Trinidad und Tobago", "Uruguay", "Venezuela", "Vereinigte Staaten",
]

ASIEN = [
    "Afghanistan", "Armenien", "Aserbaidschan", "Bahrain", "Bangladesch",
    "Bhutan", "Brunei", "China", "Georgien", "Indien", "Indonesien", "Irak",
    "Iran", "Israel", "Japan", "Jemen", "Jordanien", "Kambodscha", "Kasachstan",
    "Katar", "Kirgisistan", "Kuwait", "Laos", "Libanon", "Malaysia",
    "Malediven", "Mongolei", "Myanmar", "Nepal", "Nordkorea", "Oman",
    "Osttimor", "Pakistan", "Palästina", "Philippinen", "Saudi-Arabien",
    "Singapur", "Sri Lanka", "Südkorea", "Syrien", "Tadschikistan", "Thailand",
    "Türkei", "Turkmenistan", "Usbekistan", "Vereinigte Arabische Emirate",
    "Vietnam",
]

EUROPA = [
    "Albanien", "Andorra", "Belarus", "Belgien", "Bosnien und Herzegowina",
    "Bulgarien", "Dänemark", "Deutschland", "Estland", "Finnland", "Frankreich",
    "Griechenland", "Irland", "Island", "Italien", "Kroatien", "Lettland",
    "Liechtenstein", "Litauen", "Luxemburg", "Malta", "Moldau", "Monaco",
    "Montenegro", "Niederlande", "Nordmazedonien", "Norwegen", "Österreich",
    "Polen", "Portugal", "Rumänien", "Russland", "San Marino", "Schweden",
    "Schweiz", "Serbien", "Slowakei", "Slowenien", "Spanien", "Tschechien",
    "Ukraine", "Ungarn", "Vatikanstadt", "Vereinigtes Königreich", "Zypern",
]

OZEANIEN = [
    "Australien", "Fidschi", "Kiribati", "Marshallinseln", "Mikronesien",
    "Nauru", "Neuseeland", "Palau", "Papua-Neuguinea", "Salomonen", "Samoa",
    "Tonga", "Tuvalu", "Vanuatu",
]

REGIONEN = {
    "Afrika": AFRIKA,
    "Amerika": AMERIKA,
    "Asien": ASIEN,
    "Europa": EUROPA,
    "Ozeanien": OZEANIEN,
}

#: (Name, Region) für alle 195 Länder.
LAENDER = [(name, region) for region, namen in REGIONEN.items() for name in namen]

#: Länder, die zu Beginn Atomwaffen besitzen.
ATOMMAECHTE = {
    "Vereinigte Staaten", "Russland", "China", "Vereinigtes Königreich",
    "Frankreich", "Indien", "Pakistan", "Nordkorea", "Israel",
}

#: Länder, deren Militär und Wirtschaft stärker gewürfelt werden.
GROSSMAECHTE = ATOMMAECHTE | {
    "Deutschland", "Japan", "Brasilien", "Türkei", "Iran", "Südkorea",
    "Saudi-Arabien", "Indonesien", "Italien", "Kanada", "Australien",
    "Ägypten", "Nigeria", "Südafrika", "Mexiko",
}
