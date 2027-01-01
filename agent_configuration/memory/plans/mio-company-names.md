# Proposed MIO companies, one per type per country

Status: installed. Made by `python agent_tools/mio_company_names.py --install`.
The names live in localisation/english/global/LOK_mio_l_english.yml, the country lists in 00_generic_organization.txt.

- One company per type, template picked at random (fixed seed, so reruns match).
- State = highest level outside the capital: arms factories for tanks, dockyards for navy, airbases for air, civilian factories for materiel. On ties, a state the country has not used yet.
- State names are exactly as on the map. Only the company wording is translated: German for Katzen nations, French for Roqualian ones, Dutch for KTN and BKM.
- Not used as a name: Near/Far states, numbered states, double compass names ("South Northern Ezicania").
- Siegebreakers need 10 arms factories, battleships 8 dockyards, heavy aircraft 10 airbase levels. Naval aircraft need a dockyard.
- No armored car companies.
- After each name: source state id (level there). `-` is a National fallback.

## Countries on the map at start

| Tag | Country | Lang | Tank | Navy | Air | Materiel |
|---|---|---|---|---|---|---|
| ACR | Amphibia | EN | Cancrigrad Infantry Support Armor Manufacturer `1327 (4)` | Cancrigrad Escort Ship Manufacturer `1327 (3)` | Malyrali Medium Aircraft Manufacturer `1326 (3)` | Pivdenien Support Equipment Manufacturer `1321 (4)` |
| AKZ | Antarktisches Kanalzone | DE | Nationale Panzerwerke `-` | Nationale Flottenwerft `-` | Nationale Leichtflugzeugwerke `-` | Nationale Waffenwerke `-` |
| ALK | Alkroa | FR | Manufacture de blindés d'appui de Xuhre `720 (1)` | Manufacture d'escorteurs de Bocerie du Sud `840 (1)` | Manufacture d'avions polyvalents de Xuhre `720 (1)` | Manufacture de canons de Xuhre `720 (4)` |
| ALT | Altarian Sanctuary | EN | National Mobile Armor Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Support Equipment Manufacturer `-` |
| ANS | Ansatarae | EN | National Tank Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Fighter Manufacturer `-` | National Support Equipment Manufacturer `-` |
| ANT | Antophilia | EN | Beeronx Tank Manufacturer `1136 (1)` | National Task Force Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | Buzzlyn Motorized Equipment Manufacturer `1140 (3)` |
| AUR | Auralia | DE | Schnellpanzerwerke Mielstadt `488 (2)` | Flottenwerft Neu-Meowleans `1407 (1)` | Mehrzweckflugzeugwerke Mewzley `116 (1)` | Geschützwerke Altestadt `522 (2)` |
| AXO | Axolina | EN | North Quiveria Infantry Support Armor Manufacturer `1090 (1)` | National Task Force Ship Manufacturer `-` | North Quiveria Aircraft Manufacturer `1090 (1)` | North Quiveria Infantry Equipment Manufacturer `1090 (3)` |
| BAZ | Barzintonian Republic | EN | East Yinjite Forest Infantry Support Armor Manufacturer `1222 (1)` | West Novoyinjaya Submarine Manufacturer `217 (1)` | West Novoyinjaya Light Bomber Manufacturer `217 (2)` | East Yinjite Forest Artillery Manufacturer `1222 (3)` |
| BRA | Brambelon | EN | Feedwater MBT Manufacturer `983 (1)` | National Submarine Manufacturer `-` | Stollparche Light Aircraft Manufacturer `151 (1)` | Badrock Support Equipment Manufacturer `981 (2)` |
| BSS | Antarctica | DE | Schnellpanzerwerke Pidin `853 (1)` | Flottenwerft Arkalia `876 (1)` | Nationale Leichtjägerwerke `-` | Kraftfahrzeugwerke Sudbundespeng `878 (2)` |
| CAT | Catburg | DE | Panzerwerke Katkenstein `177 (2)` | Geleitschiffwerft Neu-Mewxico `1449 (1)` | Mehrzweckflugzeugwerke Grossgato `529 (3)` | Waffenwerke Mittelmewxico `534 (2)` |
| CER | Cerepisenia | EN | National Mobile Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Aircraft Manufacturer `-` | National Artillery Manufacturer `-` |
| CLE | Clermeowth | DE | Panzerwerke Westen-Tigar `582 (2)` | U-Boot-Werft Mewbiere `584 (1)` | Leichtjägerwerke Punchiestadt `583 (1)` | Geschützwerke Punchiestadt `583 (2)` |
| COU | The Council | EN | National Tank Manufacturer `-` | National Escort Ship Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| CRA | Thalothinia | EN | West Flerk Tank Manufacturer `1225 (2)` | North Tatshire Submarine Manufacturer `1238 (1)` | National Light Bomber Manufacturer `-` | Flerk Motorized Equipment Manufacturer `77 (4)` |
| CRE | Corélie | FR | Manufacture de chars rapides de Halile Septentrionale `829 (1)` | Manufacture de sous-marins de Halile Méridionale `827 (1)` | Manufacture d'avions navals de Baie Lunaire `828 (1)` | Manufacture d'armes d'infanterie de Halile Méridionale `827 (1)` |
| DAR | Darvintonia | EN | Doughnada Tank Manufacturer `1183 (1)` | Doughnada Task Force Ship Manufacturer `1183 (1)` | Doughnada Aircraft Manufacturer `1183 (3)` | Doughnada Artillery Manufacturer `1183 (2)` |
| DAW | Svitanok | EN | Svitankovia Mobile Armor Manufacturer `1248 (2)` | National Task Force Ship Manufacturer `-` | Svitankovia Multirole Aircraft Manufacturer `1248 (2)` | Northern Svitanok Desert Infantry Equipment Manufacturer `1247 (3)` |
| DOM | Dominiontracks | DE | Kampfpanzerwerke Dominiontracks `244 (1)` | Nationale Flottenwerft `-` | Nationale Mittelflugzeugwerke `-` | Kraftfahrzeugwerke Dominiontracks `244 (1)` |
| DRO | Moldoshia | EN | Frosov Infantry Support Armor Manufacturer `504 (1)` | Vampstanta Escort Ship Manufacturer `1110 (1)` | National Light Bomber Manufacturer `-` | Grovati Infantry Equipment Manufacturer `1113 (1)` |
| DUR | Duuhr Sanctuary | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| ELC | East-Laurandar Company | EN | Vey MBT Manufacturer `1059 (1)` | Southern Lebril Submarine Manufacturer `64 (1)` | National Naval Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| ELO | Elowia | DE | Panzerwerke Pawrdeaux `577 (1)` | Flottenwerft Pawrdeaux `577 (1)` | Marineflugzeugwerke Binettestadt `578 (1)` | Waffenwerke Konnon `579 (1)` |
| ENO | Enotita | EN | Kronkhanghelsk Infantry Support Armor Manufacturer `1035 (2)` | Slithervich Task Force Ship Manufacturer `990 (1)` | Copper Ridges Light Aircraft Manufacturer `993 (1)` | Slithervich Motorized Equipment Manufacturer `990 (2)` |
| EUL | Eulysses | EN | Eulyssian Interfluve Mobile Armor Manufacturer `1214 (2)` | Preballens Task Force Ship Manufacturer `1176 (1)` | Tsayan Mounts Medium Aircraft Manufacturer `1172 (2)` | Eulyssian Interfluve Motorized Equipment Manufacturer `1214 (5)` |
| FKS | Katurneria | DE | Schnellpanzerwerke Valledupèr `300 (1)` | Nationale Geleitschiffwerft `-` | Mehrzweckflugzeugwerke Solemom `284 (3)` | Geschützwerke Muffintilla `1193 (1)` |
| FLE | Mt. Fleather | EN | National MBT Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| FLM | R.M.N 3rd Fleet Marine Corps | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| FLS | 11th S.P.L.N Marine Corps | EN | National Mobile Armor Manufacturer `-` | National Task Force Ship Manufacturer `-` | South Fleatherclaw Multirole Aircraft Manufacturer `100 (1)` | National Motorized Equipment Manufacturer `-` |
| FMT | East Macaquia | EN | Southern Macaquian Ridge Tank Manufacturer `1104 (1)` | National Escort Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | Central Macaquian Ridge Motorized Equipment Manufacturer `305 (2)` |
| FOD | Katzamphibia | EN | Ost-Hydronien Siegebreaker Manufacturer `1320 (1)` | Katlantropa Dam Submarine Manufacturer `1324 (4)` | Solonien Light Fighter Manufacturer `1319 (2)` | Solonien Infantry Equipment Manufacturer `1319 (6)` |
| FOF | West Formicidea | EN | Wingchit MBT Manufacturer `1138 (2)` | National Task Force Ship Manufacturer `-` | Honeyfli Aircraft Manufacturer `1141 (1)` | Wingchit Support Equipment Manufacturer `1138 (3)` |
| FOR | Formicidea | EN | Hillsides MBT Manufacturer `1215 (1)` | Crawling Coast Submarine Manufacturer `1144 (1)` | Honk Gonk Naval Aircraft Manufacturer `500 (1)` | Honey Plains Motorized Equipment Manufacturer `195 (2)` |
| FRA | Frankfurr | DE | Schnellpanzerwerke Katza `587 (2)` | Schlachtschiffwerft Neu-Atar `1459 (1)` | Leichtbomberwerke Purrsen `58 (2)` | Geschützwerke Purrsen `58 (3)` |
| FRO | Frosilvania | EN | Fangsani MBT Manufacturer `232 (1)` | Fangsani Escort Ship Manufacturer `232 (1)` | National Medium Aircraft Manufacturer `-` | Batosani Infantry Equipment Manufacturer `1351 (1)` |
| FRU | Calderitia | EN | Calder Coasts Infantry Support Armor Manufacturer `1130 (3)` | Calderbug Escort Ship Manufacturer `1122 (1)` | Boiler Town Aircraft Manufacturer `199 (1)` | Calder Coasts Support Equipment Manufacturer `1130 (3)` |
| FSR | Ost-Roqualien | DE | Kampfpanzerwerke Mewlsass `254 (3)` | Flottenwerft Hubschestadt `236 (1)` | Mittelflugzeugwerke Pferdwaldgebiet `255 (2)` | Feldgerätewerke Hubschestadt `236 (3)` |
| FST | Purrhelmshaven | DE | Schnellpanzerwerke Narnburg `898 (1)` | U-Boot-Werft Lukastadt `900 (1)` | Leichtbomberwerke Havener `899 (1)` | Feldgerätewerke Grünfeld `302 (2)` |
| GAL | Crumblumbia | EN | Bakecaramangé MBT Manufacturer `1210 (3)` | National Escort Ship Manufacturer `-` | Medoughlin Medium Aircraft Manufacturer `1212 (3)` | North Myriad Infantry Equipment Manufacturer `501 (7)` |
| HAR | Harelyne | EN | Adhare Infantry Support Armor Manufacturer `750 (1)` | Adhare Task Force Ship Manufacturer `750 (1)` | National Medium Aircraft Manufacturer `-` | Armhop Artillery Manufacturer `752 (1)` |
| HIM | Himezulte | DE | Infanteriepanzerwerke Sud-Himezulte `591 (2)` | Nationale Geleitschiffwerft `-` | Leichtbomberwerke Sud-Himezulte `591 (10)` | Feldgerätewerke Extremeowdura `592 (2)` |
| HIV | Hivelands | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Fighter Manufacturer `-` | National Support Equipment Manufacturer `-` |
| HYP | Nordikat | DE | Kampfpanzerwerke Kopawchagen `7 (2)` | Flottenwerft Chattelin `14 (2)` | Marineflugzeugwerke Stawkholm `11 (1)` | Kraftfahrzeugwerke Kopawchagen `7 (3)` |
| IMF | Mediamus | DE | Infanteriepanzerwerke Meoneva `20 (2)` | Nationale Flottenwerft `-` | Leichtflugzeugwerke Meoneva `20 (1)` | Feldgerätewerke Rosestadt `570 (1)` |
| INT | Intaria | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| IRT | Imporia | EN | Craiovetzi MBT Manufacturer `304 (3)` | Craiovetzi Submarine Manufacturer `304 (2)` | National Naval Aircraft Manufacturer `-` | Craiovetzi Support Equipment Manufacturer `304 (5)` |
| ITZ | Itzoltenia | EN | National Tank Manufacturer `-` | National Submarine Manufacturer `-` | Neunovien Hills Light Fighter Manufacturer `246 (2)` | New Novarat Infantry Equipment Manufacturer `943 (2)` |
| IZW | Izwae | EN | Usswaeri Tank Manufacturer `971 (1)` | National Escort Ship Manufacturer `-` | Izwivin Light Fighter Manufacturer `341 (3)` | Usswaeri Support Equipment Manufacturer `971 (2)` |
| KAP | Kapgi | EN | Orient Kapus MBT Manufacturer `262 (1)` | Aqùkàr Escort Ship Manufacturer `796 (1)` | Orient Kapus Light Fighter Manufacturer `262 (1)` | Indsitra Support Equipment Manufacturer `797 (4)` |
| KAR | Karrotia | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| KEP | Quepler | FR | Manufacture de chars de rupture de Saumurie `1023 (2)` | Manufacture de navires d'escadre de Roqtreal `1018 (1)` | Manufacture d'avions navals de Baltiquie Inferieure `358 (3)` | Manufacture de matériel de soutien de Roqtreal `1018 (5)` |
| KHA | Goatlandia | EN | Goaghan Steppes Tank Manufacturer `311 (1)` | National Submarine Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | Khatshaeta Artillery Manufacturer `267 (1)` |
| KHO | Kholina | EN | East The Valley Mobile Armor Manufacturer `1280 (1)` | National Escort Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | The Valley Support Equipment Manufacturer `378 (2)` |
| KKN | Krokatzia | DE | Kampfpanzerwerke Kronkishes Enonita `71 (2)` | Flottenwerft Lorisgrad `1043 (1)` | Mittelflugzeugwerke Magnitokronsk `128 (2)` | Kraftfahrzeugwerke Nordkraben `1046 (2)` |
| KOA | Cookiastille | EN | Callidus Tank Manufacturer `1175 (1)` | National Escort Ship Manufacturer `-` | Bragallet Medium Aircraft Manufacturer `1174 (1)` | Callidus Support Equipment Manufacturer `1175 (3)` |
| KOL | Kolekhia | EN | Sanguine Hills Tank Manufacturer `143 (1)` | National Escort Ship Manufacturer `-` | National Aircraft Manufacturer `-` | Sanguine Hills Motorized Equipment Manufacturer `143 (1)` |
| KPK | Sudflutstadt | DE | Schnellpanzerwerke Wialletstadt `599 (1)` | Nationale U-Boot-Werft `-` | Flugzeugwerke Wialletstadt `599 (3)` | Feldgerätewerke Katzenfluss `146 (4)` |
| KTN | Katteneiland | NL | Infanterietankfabriek Miauwhattan `382 (2)` | Onderzeebootwerf Miauwhattan `382 (5)` | Lichte-vliegtuigfabriek N.Pawsterdam South `832 (8)` | Geschutfabriek Miauwhattan `382 (4)` |
| KTW | Katown | DE | Nationale Panzerwerke `-` | Nationale U-Boot-Werft `-` | Nationale Leichtflugzeugwerke `-` | Nationale Feldgerätewerke `-` |
| KTZ | Herzlands | DE | Nationale Panzerwerke `-` | Nationale Flottenwerft `-` | Leichtjägerwerke Osmic Uplands `679 (1)` | Nationale Waffenwerke `-` |
| KUS | Kingdom of Kusnurk | EN | Solkatzen Isle Mobile Armor Manufacturer `213 (1)` | Solkatzen Isle Escort Ship Manufacturer `213 (3)` | Solkatzen Isle Light Fighter Manufacturer `213 (4)` | Krrama Artillery Manufacturer `225 (3)` |
| LAK | Laurendaar | DE | Kampfpanzerwerke Fleupport `3 (1)` | Flottenwerft Ciptol `1311 (1)` | Leichtjägerwerke Tiplett `10 (1)` | Feldgerätewerke Western Broukburn `1067 (1)` |
| LAU | Laurandar | EN | Pico Mobile Armor Manufacturer `6 (1)` | Laurnsums Docks Submarine Manufacturer `17 (1)` | Lakshire Multirole Aircraft Manufacturer `1073 (1)` | Ibrumopolis Infantry Equipment Manufacturer `469 (2)` |
| LIO | Lionita | DE | Sturmpanzerwerke Pawstion `159 (2)` | Nationale U-Boot-Werft `-` | Mehrzweckflugzeugwerke Katstone `545 (3)` | Feldgerätewerke Lyuinwald `547 (1)` |
| LMB | Eastern Roqualia | FR | Manufacture de blindés d'appui de Dofusbourg `299 (1)` | Manufacture de navires d'escadre de Dofusbourg `299 (1)` | Manufacture d'avions polyvalents de Saumme `744 (2)` | Manufacture de matériel de soutien de Biti `301 (2)` |
| LTR | Loutterie | EN | Pawmariens MBT Manufacturer `403 (1)` | Ottenon Task Force Ship Manufacturer `1347 (3)` | Pawmariens Aircraft Manufacturer `403 (3)` | Pawmariens Artillery Manufacturer `403 (3)` |
| MAG | Magma Legions | EN | National Mobile Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Light Bomber Manufacturer `-` | National Support Equipment Manufacturer `-` |
| MAJ | Majakhemer | EN | National MBT Manufacturer `-` | National Submarine Manufacturer `-` | National Light Fighter Manufacturer `-` | South Irkentia Support Equipment Manufacturer `1284 (1)` |
| MCF | Gallopia | EN | Gallopia MBT Manufacturer `265 (1)` | Bremareton Escort Ship Manufacturer `725 (1)` | Northern Pegasia Multirole Aircraft Manufacturer `729 (5)` | Greenwater Support Equipment Manufacturer `294 (3)` |
| MEC | Meorseilles | DE | Panzerwerke Esmestadt `644 (1)` | Flottenwerft Esmestadt `644 (2)` | Mehrzweckflugzeugwerke Esmestadt `644 (2)` | Feldgerätewerke Esmestadt `644 (3)` |
| MEO | Meon | DE | Kampfpanzerwerke Yarnis Bergen `595 (3)` | Nationale Geleitschiffwerft `-` | Nationale Flugzeugwerke `-` | Geschützwerke Nordessenstaaten `594 (2)` |
| MER | Mercuria | EN | Port Moll Mobile Armor Manufacturer `1128 (1)` | Rowninalesna Submarine Manufacturer `1290 (1)` | Fajnawysp Light Aircraft Manufacturer `56 (3)` | Zachokran Motorized Equipment Manufacturer `1293 (2)` |
| MEW | Meownich | DE | Infanteriepanzerwerke Katzberg `557 (2)` | Geleitschiffwerft Lynxsi `122 (1)` | Leichtflugzeugwerke Katzberg `557 (3)` | Geschützwerke Ost-Lynxsi `487 (2)` |
| MON | Interflusionian Lunar Defence System Authority | EN | National Infantry Support Armor Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| MUL | Verdkaarne Guild-Cities | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | Muldvarpe Coasts Medium Aircraft Manufacturer `812 (3)` | National Infantry Equipment Manufacturer `-` |
| MUN | Muno | EN | National MBT Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Artillery Manufacturer `-` |
| NAE | Solakanzia | EN | National Infantry Support Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Light Fighter Manufacturer `-` | National Support Equipment Manufacturer `-` |
| NAV | Feline Sea | DE | Panzerwerke Bamsens Dock `32 (2)` | Schlachtschiffwerft Bamsens Dock `32 (6)` | Leichtflugzeugwerke Pawmuda `60 (1)` | Geschützwerke Bamsens Dock `32 (2)` |
| NEK | Nekaston | EN | Yarnington Tank Manufacturer `745 (1)` | Isle of Nyan Escort Ship Manufacturer `287 (1)` | Wome Aircraft Manufacturer `286 (2)` | Wome Support Equipment Manufacturer `286 (2)` |
| NEU | Pawmur | DE | Schnellpanzerwerke Mimimi `604 (4)` | Geleitschiffwerft Eliottown `602 (1)` | Mittelflugzeugwerke Mimimi `604 (2)` | Feldgerätewerke Mimimi `604 (3)` |
| NFS | Novania | EN | Novastaati MBT Manufacturer `330 (1)` | Novhurst Submarine Manufacturer `1357 (1)` | Novastaati Naval Aircraft Manufacturer `330 (2)` | Novastaati Artillery Manufacturer `330 (3)` |
| NKB | Neu-Kibbles | DE | Panzerwerke Narnburg `544 (2)` | Nationale U-Boot-Werft `-` | Leichtjägerwerke Clawsoule `79 (1)` | Feldgerätewerke Narnburg `544 (2)` |
| NKC | Nekeoxia | EN | Exene Tank Manufacturer `575 (1)` | Fort Keneexno Task Force Ship Manufacturer `576 (1)` | Aeries Naval Aircraft Manufacturer `574 (2)` | Ooooex Artillery Manufacturer `49 (3)` |
| NKS | New Kastra | EN | Southern New Kastra Infantry Support Armor Manufacturer `896 (1)` | Western New Kastra Submarine Manufacturer `895 (2)` | Northern New Kastra Medium Aircraft Manufacturer `894 (2)` | Southern New Kastra Support Equipment Manufacturer `896 (1)` |
| NMI | Nitromethania | EN | Hammerhand Tank Manufacturer `498 (4)` | Kobalt Task Force Ship Manufacturer `608 (5)` | Titanus Aircraft Manufacturer `610 (3)` | Ajax Support Equipment Manufacturer `607 (5)` |
| OER | Oerwoud | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| OST | Stronien | DE | Panzerwerke Los Kibbles `1558 (2)` | Nationale Geleitschiffwerft `-` | Leichtjägerwerke Stronya `89 (2)` | Feldgerätewerke Stronberg `651 (3)` |
| PAN | Pangmalia | EN | Meghaduta Infantry Support Armor Manufacturer `1205 (2)` | Meghaduta Submarine Manufacturer `1205 (1)` | Meerut Light Fighter Manufacturer `1204 (2)` | Meghaduta Support Equipment Manufacturer `1205 (3)` |
| PAR | Paraneon | EN | Tipanum Mobile Armor Manufacturer `977 (1)` | National Task Force Ship Manufacturer `-` | National Aircraft Manufacturer `-` | Goprdus Artillery Manufacturer `976 (1)` |
| PAW | Pawris | DE | Schnellpanzerwerke Meowntreal `646 (4)` | Nationale U-Boot-Werft `-` | Leichtflugzeugwerke Ost-Meonelux `474 (2)` | Kraftfahrzeugwerke Luxempaw `647 (3)` |
| PER | Glitchopia | FR | Manufacture de blindés d'appui d'Oueston `732 (1)` | Manufacture de navires d'escadre de Teksasse `323 (1)` | Manufacture de chasseurs légers d'Animéquitaine `321 (1)` | Manufacture de matériel de soutien de Fossemontre `733 (3)` |
| PGN | Piertugal | EN | National Infantry Support Armor Manufacturer `-` | National Submarine Manufacturer `-` | Aveibrigado Aircraft Manufacturer `234 (2)` | Aveibrigado Support Equipment Manufacturer `234 (5)` |
| PLA | Plaveta | EN | Silal Mobile Armor Manufacturer `421 (1)` | National Task Force Ship Manufacturer `-` | Eastern Hushed Forest Light Bomber Manufacturer `426 (1)` | Silal Infantry Equipment Manufacturer `421 (3)` |
| PLR | Paluushia | EN | Grandbun Woods Mobile Armor Manufacturer `788 (5)` | Hareport Submarine Manufacturer `787 (1)` | National Light Aircraft Manufacturer `-` | Chaparallia Support Equipment Manufacturer `1287 (1)` |
| PMA | Rosthariland | EN | Funghrène Mobile Armor Manufacturer `1242 (1)` | Funghrène Escort Ship Manufacturer `1242 (1)` | National Light Fighter Manufacturer `-` | Funghrène Infantry Equipment Manufacturer `1242 (2)` |
| PMC | Oyskterland | EN | West Lokout MBT Manufacturer `1092 (1)` | National Submarine Manufacturer `-` | West Lokout Aircraft Manufacturer `1092 (1)` | West Lokout Infantry Equipment Manufacturer `1092 (2)` |
| PMD | Wacegia | EN | Fungalhalla Tank Manufacturer `1099 (2)` | National Escort Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | Fungalhalla Artillery Manufacturer `1099 (6)` |
| PMM | Western Puffiland | EN | Shroomyad MBT Manufacturer `1088 (1)` | National Task Force Ship Manufacturer `-` | Shroomyad Medium Aircraft Manufacturer `1088 (1)` | Shroomyad Artillery Manufacturer `1088 (3)` |
| PMT | Shurlidy | EN | East Lokout Mobile Armor Manufacturer `1335 (1)` | National Task Force Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| PMW | Vostadaur | EN | East Puffy Island Tank Manufacturer `1331 (6)` | National Submarine Manufacturer `-` | Morel Falls Light Aircraft Manufacturer `494 (1)` | East Puffy Island Artillery Manufacturer `1331 (2)` |
| POT | Potkin | DE | Kampfpanzerwerke Pawmur `15 (2)` | U-Boot-Werft Pawmur `15 (1)` | Nationale Mehrzweckflugzeugwerke `-` | Geschützwerke Pawmur `15 (1)` |
| PRC | Grande Rozzmione | EN | Amburbia Mobile Armor Manufacturer `1375 (2)` | Castellaquercia Task Force Ship Manufacturer `815 (4)` | Amburbia Naval Aircraft Manufacturer `1375 (5)` | Amburbia Artillery Manufacturer `1375 (8)` |
| PRL | Brandenpurr | DE | Panzerwerke Ataropolis `512 (2)` | Flottenwerft Purrlin `192 (3)` | Marineflugzeugwerke Liaküste `510 (4)` | Geschützwerke Atarstadt `515 (2)` |
| PTQ | Ezikanien | DE | Schnellpanzerwerke Ezikat `564 (1)` | Nationale Flottenwerft `-` | Großflugzeugwerke Kattenburg Airbase `324 (10)` | Kraftfahrzeugwerke Middenpaw `567 (2)` |
| PUF | Puffiland | EN | Tripuffli Mobile Armor Manufacturer `1332 (1)` | National Submarine Manufacturer `-` | North Lokout Aircraft Manufacturer `162 (1)` | Tripuffli Support Equipment Manufacturer `1332 (2)` |
| ROQ | Roqualia | FR | Manufacture de chars rapides de Poitouamie `292 (1)` | Manufacture de navires d'escadre de Démotagne `285 (1)` | Manufacture d'avions moyens de Cularie `737 (3)` | Manufacture de véhicules militaires de Moulinet `736 (7)` |
| RQA | Roquaine | FR | Manufacture de blindés d'appui de Neustruken `245 (1)` | Manufacture d'escorteurs de Neustruken `245 (1)` | Manufacture d'avions légers de Neustruken `245 (2)` | Manufacture d'armes d'infanterie de Neustruken `245 (2)` |
| RQP | Roqkatzpoljia | EN | National MBT Manufacturer `-` | East Kobalt Escort Ship Manufacturer `1056 (2)` | National Light Bomber Manufacturer `-` | East Kobalt Motorized Equipment Manufacturer `1056 (4)` |
| RSA | Roqualian Strait Authority | FR | Manufacture nationale de blindés d'appui `-` | Manufacture nationale de navires d'escadre `-` | Manufacture nationale de chasseurs légers `-` | Manufacture nationale de matériel de soutien `-` |
| RST | Rustalia | FR | Manufacture de chars rapides d'Epoustouflant `1167 (1)` | Manufacture de sous-marins de Marine Tranquille `1164 (1)` | Manufacture d'avions polyvalents de Jeunes-Habitants `1166 (2)` | Manufacture de véhicules militaires de Tilque `215 (3)` |
| SAR | Saru | EN | Saru MBT Manufacturer `506 (1)` | Makaktun Escort Ship Manufacturer `1103 (1)` | Bostroolia Light Bomber Manufacturer `1102 (1)` | Saru Motorized Equipment Manufacturer `506 (4)` |
| SIL | Nordherzlands | DE | Panzerwerke Nord-Katown `34 (5)` | Schlachtschiffwerft Pawmalay `19 (2)` | Marineflugzeugwerke Clawrence `47 (5)` | Waffenwerke Westen-Katown `36 (5)` |
| SLC | Sillicron Continuum | EN | Naval Hub Infantry Support Armor Manufacturer `1305 (4)` | Quantus Hub Escort Ship Manufacturer `1291 (2)` | National Aircraft Manufacturer `-` | Naval Hub Motorized Equipment Manufacturer `1305 (3)` |
| SLR | Solaria | EN | Pyrrhus MBT Manufacturer `821 (2)` | Southern Venusia Task Force Ship Manufacturer `1013 (1)` | Northern Solity Light Bomber Manufacturer `327 (2)` | Northern Solity Infantry Equipment Manufacturer `327 (7)` |
| SMI | Smileycatia | DE | Panzerwerke Granajón `1186 (1)` | Nationale Geleitschiffwerft `-` | Nationale Mehrzweckflugzeugwerke `-` | Kraftfahrzeugwerke Cookartagena `247 (5)` |
| SMP | Swamplands | EN | Kealand MBT Manufacturer `790 (2)` | Platishire Battleship Manufacturer `380 (1)` | Platéire Medium Aircraft Manufacturer `352 (3)` | Kealand Infantry Equipment Manufacturer `790 (6)` |
| SNO | Snowdonia | EN | East Meogartha Mobile Armor Manufacturer `461 (1)` | South Fleupport Submarine Manufacturer `463 (1)` | National Naval Aircraft Manufacturer `-` | South Ciptol Artillery Manufacturer `464 (2)` |
| SOB | Sobakiland | EN | Cutelogne Tank Manufacturer `630 (3)` | Blasteropolis Battleship Manufacturer `490 (2)` | Blasterian Canal Aircraft Manufacturer `626 (5)` | Sankt Mikhailsburg Artillery Manufacturer `482 (3)` |
| SOF | Ravka | EN | Greater Solstice Infantry Support Armor Manufacturer `437 (1)` | Chaisen Escort Ship Manufacturer `960 (1)` | Irkentia Multirole Aircraft Manufacturer `435 (2)` | Greater Solstice Motorized Equipment Manufacturer `437 (3)` |
| SPT | Spri Tribes | EN | Lisbonbon MBT Manufacturer `1178 (1)` | National Escort Ship Manufacturer `-` | Doughvila Aircraft Manufacturer `288 (3)` | Lisbonbon Artillery Manufacturer `1178 (5)` |
| STR | Struken | DE | Schnellpanzerwerke Mewport `551 (1)` | Flottenwerft Katzhaus `104 (1)` | Leichtjägerwerke Katzhaus `104 (3)` | Geschützwerke Felinda `98 (1)` |
| TAI | Tailsbaden | DE | Sturmpanzerwerke Ostikar `1454 (2)` | Nationale U-Boot-Werft `-` | Flugzeugwerke Mewselle `535 (1)` | Feldgerätewerke Katzbrucken `536 (3)` |
| TAK | Takicardie | FR | Manufacture nationale de chars de combat `-` | Manufacture de sous-marins de Tak-Icar `347 (1)` | Manufacture nationale d'avions `-` | Manufacture d'armes d'infanterie de Die `340 (1)` |
| TEM | Southern Enotita | EN | North Slithervich Mobile Armor Manufacturer `1312 (5)` | North Slithervich Task Force Ship Manufacturer `1312 (1)` | North Slithervich Light Fighter Manufacturer `1312 (3)` | North Slithervich Artillery Manufacturer `1312 (2)` |
| TEN | Tenetianen | EN | Parachute Siegebreaker Manufacturer `843 (3)` | National Task Force Ship Manufacturer `-` | Lomo Light Bomber Manufacturer `845 (1)` | Datlof Motorized Equipment Manufacturer `354 (2)` |
| TUN | Tundraboria | EN | Nouvelle-Chaville Siegebreaker Manufacturer `430 (3)` | Nouvelle-Chaville Submarine Manufacturer `430 (2)` | National Medium Aircraft Manufacturer `-` | Nouvelle-Chaville Infantry Equipment Manufacturer `430 (4)` |
| UMR | Soban | EN | Paktu MBT Manufacturer `209 (1)` | National Escort Ship Manufacturer `-` | Paktu Light Fighter Manufacturer `209 (2)` | Paktu Infantry Equipment Manufacturer `209 (5)` |
| URS | Urscydia | EN | Big Rock Tank Manufacturer `1258 (1)` | Port Urscyd Task Force Ship Manufacturer `1228 (1)` | Bearton Multirole Aircraft Manufacturer `1223 (2)` | Big Rock Support Equipment Manufacturer `1258 (4)` |
| USS | North Urscydia | EN | Northern Ezicania Infantry Support Armor Manufacturer `92 (1)` | National Escort Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | Northern Ezicania Infantry Equipment Manufacturer `92 (1)` |
| UST | South Zuspriland | EN | Burgeros MBT Manufacturer `1202 (3)` | Koasski Task Force Ship Manufacturer `1181 (1)` | Burgeros Aircraft Manufacturer `1202 (3)` | Burgeros Support Equipment Manufacturer `1202 (7)` |
| VAR | Vardalvia | EN | Albatlulia Infantry Support Armor Manufacturer `184 (2)` | Drooradin Task Force Ship Manufacturer `251 (1)` | National Light Aircraft Manufacturer `-` | Nibamt Motorized Equipment Manufacturer `1129 (2)` |
| VAS | Vasmar | EN | Extreme Ridges Tank Manufacturer `444 (1)` | Arctic Shores Escort Ship Manufacturer `410 (1)` | Seaside Groves Naval Aircraft Manufacturer `415 (4)` | Arctic Shores Motorized Equipment Manufacturer `410 (2)` |
| VIV | Vivhilland | EN | National Siegebreaker Manufacturer `-` | National Submarine Manufacturer `-` | National Light Fighter Manufacturer `-` | South Katezic Support Equipment Manufacturer `130 (2)` |
| VIX | Vixenoidia | EN | Yeryk Tank Manufacturer `849 (1)` | Buyrity Escort Ship Manufacturer `274 (1)` | Tyurna Multirole Aircraft Manufacturer `261 (1)` | Yeryk Motorized Equipment Manufacturer `849 (9)` |
| VLN | Valenciana Millenia | EN | National Tank Manufacturer `-` | National Submarine Manufacturer `-` | Iron Basin Light Fighter Manufacturer `830 (3)` | National Artillery Manufacturer `-` |
| VPL | Vespidia | EN | Gallifly Infantry Support Armor Manufacturer `1131 (2)` | National Task Force Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| WAC | Krokatzia | DE | Infanteriepanzerwerke Varinka `614 (2)` | Geleitschiffwerft Pawcegi `616 (2)` | Flugzeugwerke Teragaron `617 (2)` | Waffenwerke Celstor `563 (2)` |
| WPR | Solagnaw | DE | Schnellpanzerwerke North Katzil `527 (2)` | Nationale Geleitschiffwerft `-` | Leichtjägerwerke Western Grand Hills `136 (1)` | Feldgerätewerke Cuddlezone `142 (2)` |
| WSF | West Flusion | EN | Crngrad Megapolis Mobile Armor Manufacturer `908 (3)` | North Arlenisk Submarine Manufacturer `913 (2)` | Neubelkan Aircraft Manufacturer `489 (2)` | Crngrad Megapolis Infantry Equipment Manufacturer `908 (8)` |
| XEN | Xenon | EN | National MBT Manufacturer `-` | National Submarine Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| XIR | Xealeaviu | EN | Aelveahein Infantry Support Armor Manufacturer `891 (3)` | Taevuirae Escort Ship Manufacturer `291 (1)` | Xeirko Naval Aircraft Manufacturer `890 (2)` | Aelveahein Artillery Manufacturer `891 (8)` |
| ZUS | Zuspri | EN | Kandlejhood Mobile Armor Manufacturer `623 (2)` | Kandlejhood Task Force Ship Manufacturer `623 (2)` | Empayre Light Bomber Manufacturer `468 (1)` | Kandlejhood Infantry Equipment Manufacturer `623 (3)` |

## Countries without land at start (ranked by core states)

| Tag | Country | Lang | Tank | Navy | Air | Materiel |
|---|---|---|---|---|---|---|
| AAA | Anarchy | DE | Nationale Schnellpanzerwerke `-` | Nationale U-Boot-Werft `-` | Nationale Leichtflugzeugwerke `-` | Nationale Feldgerätewerke `-` |
| AKH | Akazian Imperial Hegemony | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| AKR | Kattailhaim | DE | Nationale Infanteriepanzerwerke `-` | Nationale Flottenwerft `-` | Nationale Leichtjägerwerke `-` | Nationale Waffenwerke `-` |
| BAS | Bassrepublik | DE | Infanteriepanzerwerke Solkatzia `514 (1)` | Geleitschiffwerft Solkatzia `514 (2)` | Mehrzweckflugzeugwerke Liaküste `510 (4)` | Feldgerätewerke Liaküste `510 (2)` |
| BKI | Baker's Isle | EN | National MBT Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| BKL | Bakerlastan | EN | National MBT Manufacturer `-` | National Submarine Manufacturer `-` | National Light Fighter Manufacturer `-` | National Support Equipment Manufacturer `-` |
| BKM | Bondskrijgsmacht | NL | Nationale Gevechtstankfabriek `-` | Nationale Vlootwerf `-` | Nationale Lichte-bommenwerperfabriek `-` | Nationale Veldmaterieelfabriek `-` |
| BLA | Ballatonne | EN | Siaufokisj Tank Manufacturer `196 (1)` | National Escort Ship Manufacturer `-` | Kisastrat Light Fighter Manufacturer `939 (1)` | Lake Ballatonne Support Equipment Manufacturer `928 (1)` |
| BLM | Nordikat | DE | Infanteriepanzerwerke Felineheim `663 (1)` | U-Boot-Werft Nordansicht `661 (1)` | Flugzeugwerke Nordansicht `661 (4)` | Kraftfahrzeugwerke Nordansicht `661 (1)` |
| BOC | Bocérie | FR | Manufacture nationale de chars de combat `-` | Manufacture d'escorteurs de Qualicie `739 (1)` | Manufacture d'avions polyvalents d'Illiberie `723 (2)` | Manufacture de matériel de soutien de Qualicie `739 (1)` |
| BPT | Blank Puppet Template | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| BRU | Bruvergne | FR | Manufacture nationale de chars `-` | Manufacture nationale de sous-marins `-` | Manufacture d'avions polyvalents de Latarada `295 (2)` | Manufacture de matériel de soutien de Pouldrezique `306 (2)` |
| CHE | Chesedgrad | DE | Nationale Panzerwerke `-` | Geleitschiffwerft Banata `905 (1)` | Nationale Leichtbomberwerke `-` | Geschützwerke Isthriciti `495 (2)` |
| CHL | Holy See of Chocland | EN | National Tank Manufacturer `-` | National Submarine Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| CKJ | Cookiejaragua | EN | National Tank Manufacturer `-` | National Submarine Manufacturer `-` | National Light Bomber Manufacturer `-` | National Artillery Manufacturer `-` |
| CKL | Choklodia | EN | National MBT Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| CKT | Coketopia | EN | National Infantry Support Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Light Fighter Manufacturer `-` | National Support Equipment Manufacturer `-` |
| CNE | Cinamonian Empire | EN | National MBT Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Artillery Manufacturer `-` |
| CRB | Crumbladesh | EN | National MBT Manufacturer `-` | National Submarine Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| DEM | Démotagne | FR | Manufacture nationale de chars rapides `-` | Manufacture d'escorteurs d'Owaeville `718 (1)` | Manufacture d'avions d'Owaeville `718 (2)` | Manufacture d'armes d'infanterie d'Owaeville `718 (2)` |
| DHA | Dhalmaciti | EN | Kroassiciti Infantry Support Armor Manufacturer `934 (1)` | Dhalmaciti Escort Ship Manufacturer `936 (1)` | Kroassiciti Light Aircraft Manufacturer `934 (1)` | Flusojdina Motorized Equipment Manufacturer `178 (2)` |
| EHA | Kingdom of East Harania | EN | Jolloin Tank Manufacturer `429 (1)` | Tempere Submarine Manufacturer `443 (1)` | National Light Aircraft Manufacturer `-` | Pysya Artillery Manufacturer `865 (1)` |
| FEN | Ice Kingdom of Antarctica | EN | Sudbundespeng MBT Manufacturer `878 (1)` | Arkalia Battleship Manufacturer `876 (1)` | National Naval Aircraft Manufacturer `-` | Sudbundespeng Artillery Manufacturer `878 (2)` |
| FKN | Belkansavet | DE | Infanteriepanzerwerke Temenice `917 (1)` | Geleitschiffwerft Temenice `917 (1)` | Nationale Flugzeugwerke `-` | Kraftfahrzeugwerke Roquajevo `916 (3)` |
| GLI | Gallicie | FR | Manufacture nationale de chars rapides `-` | Manufacture nationale d'escorteurs `-` | Manufacture d'avions de Styvellines `742 (2)` | Manufacture d'armes d'infanterie de Portélie `1448 (2)` |
| IAT | Imperial Arctic Territory | EN | National Tank Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Fighter Manufacturer `-` | National Support Equipment Manufacturer `-` |
| IOS | Ilyanian | EN | National MBT Manufacturer `-` | National Submarine Manufacturer `-` | National Aircraft Manufacturer `-` | National Artillery Manufacturer `-` |
| JAA | Jaatunud Protocracy | EN | Mount Wolfu Tank Manufacturer `454 (1)` | Foxsnot Submarine Manufacturer `873 (1)` | National Aircraft Manufacturer `-` | Neufennhause Motorized Equipment Manufacturer `874 (1)` |
| JCR | Creeo | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| JDN | Denerth | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| JGL | Glaka | EN | National Mobile Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| JLD | Ledigen | EN | National Infantry Support Armor Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Fighter Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| JMG | Magmoon | EN | National Infantry Support Armor Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| JML | Mlekane | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| JNS | Nesar | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| JOS | Ostophe | EN | National MBT Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| JSR | Sur | EN | National Infantry Support Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Fighter Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| JVE | Veene | EN | National Tank Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| JZF | Zefi | EN | National MBT Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| KIP | Free Katzen Republic of Kipu | DE | Nationale Panzerwerke `-` | Nationale Geleitschiffwerft `-` | Nationale Flugzeugwerke `-` | Nationale Feldgerätewerke `-` |
| KKH | Meowenberg | DE | Panzerwerke Leop `30 (3)` | Geleitschiffwerft Chantaw `660 (2)` | Mehrzweckflugzeugwerke Mewbert `27 (4)` | Feldgerätewerke Mewbert `27 (3)` |
| KKS | Kukki Shogunate | EN | National Infantry Support Armor Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Artillery Manufacturer `-` |
| KOT | Roquijgrad | DE | Panzerwerke Kribble `1115 (1)` | Geleitschiffwerft Felinenkost `1117 (1)` | Leichtjägerwerke Eblawsen `235 (1)` | Geschützwerke Kribble `1115 (6)` |
| KPE | Kapilan | EN | National Mobile Armor Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | Indsitra Motorized Equipment Manufacturer `797 (4)` |
| KRO | Kronk | EN | Malyrali MBT Manufacturer `1326 (2)` | Katlantropa Dam Battleship Manufacturer `1324 (4)` | Malyrali Naval Aircraft Manufacturer `1326 (3)` | Volgokronk Motorized Equipment Manufacturer `226 (3)` |
| KSL | Südmitteland | EN | Hammerhand Siegebreaker Manufacturer `498 (4)` | Kobalt Task Force Ship Manufacturer `608 (5)` | Titanus Light Fighter Manufacturer `610 (3)` | Ajax Infantry Equipment Manufacturer `607 (5)` |
| KTV | Meop | DE | Nationale Infanteriepanzerwerke `-` | Nationale Geleitschiffwerft `-` | Nationale Leichtbomberwerke `-` | Nationale Waffenwerke `-` |
| KVK | Meo | DE | Infanteriepanzerwerke Yarnfelde `665 (1)` | Nationale Flottenwerft `-` | Leichtflugzeugwerke Felinesiedlung `664 (2)` | Geschützwerke Meowgeve `23 (2)` |
| MAC | Maizeyria | EN | National Mobile Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| MCR | Dominion of Macareon | EN | National Mobile Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Light Bomber Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| MRI | Merries | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Multirole Aircraft Manufacturer `-` | National Artillery Manufacturer `-` |
| NDB | Ostblasteria | DE | Panzerwerke Cutelogne `630 (3)` | Nationale U-Boot-Werft `-` | Nationale Leichtflugzeugwerke `-` | Kraftfahrzeugwerke Cutelogne `630 (1)` |
| NDF | Neuvorian | EN | National Siegebreaker Manufacturer `-` | National Submarine Manufacturer `-` | National Naval Aircraft Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| NDR | Nord-Droogien | DE | Panzerwerke New Dogeheit `948 (1)` | Geleitschiffwerft Droogenstadt `942 (1)` | Nationale Flugzeugwerke `-` | Waffenwerke Diberre Woods `947 (1)` |
| NGE | Nouvelle-Gergovie | FR | Manufacture nationale de blindés d'appui `-` | Manufacture nationale de navires d'escadre `-` | Manufacture nationale de chasseurs légers `-` | Manufacture nationale de canons `-` |
| NJC | Norjcookieja | EN | National Infantry Support Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Artillery Manufacturer `-` |
| NKR | Northern Kronk | EN | Kronkishes Enonita Mobile Armor Manufacturer `71 (2)` | Shripenstadt Task Force Ship Manufacturer `1316 (1)` | Kattailsburg Light Bomber Manufacturer `1516 (2)` | South Crabby Shores Infantry Equipment Manufacturer `1037 (2)` |
| NRW | Arscalia | EN | National Tank Manufacturer `-` | National Submarine Manufacturer `-` | National Medium Aircraft Manufacturer `-` | National Artillery Manufacturer `-` |
| NVO | Novoshia | EN | Cape Novi Mobile Armor Manufacturer `951 (1)` | Gortian Prairie Submarine Manufacturer `950 (1)` | National Light Fighter Manufacturer `-` | Novania's Shores Support Equipment Manufacturer `949 (1)` |
| NWG | Norwegen | DE | Nationale Infanteriepanzerwerke `-` | Nationale U-Boot-Werft `-` | Nationale Mittelflugzeugwerke `-` | Nationale Waffenwerke `-` |
| OBS | Obscurie | FR | Manufacture nationale de blindés d'appui `-` | Manufacture d'escorteurs de Coquorèze `1434 (1)` | Manufacture d'avions navals de Kaillen `735 (2)` | Manufacture d'armes d'infanterie de Vasiekoi `724 (1)` |
| ORE | Greater Oredsk | EN | Srednjezemland Mobile Armor Manufacturer `491 (1)` | Khesedien Submarine Manufacturer `150 (1)` | National Naval Aircraft Manufacturer `-` | Northern Nerva Support Equipment Manufacturer `920 (2)` |
| PEN | Penguin Communities | EN | Sudbundespeng Tank Manufacturer `878 (1)` | Seeker's Cove Escort Ship Manufacturer `877 (1)` | National Multirole Aircraft Manufacturer `-` | Sudbundespeng Artillery Manufacturer `878 (2)` |
| PLI | Pawldrininsel | DE | Nationale Kampfpanzerwerke `-` | Nationale Geleitschiffwerft `-` | Nationale Leichtflugzeugwerke `-` | Nationale Geschützwerke `-` |
| PLZ | Platzchenia | EN | National MBT Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| PMB | Pawmalay | DE | Kampfpanzerwerke Atarbuhl `375 (1)` | Nationale U-Boot-Werft `-` | Marineflugzeugwerke Atarbuhl `375 (4)` | Nationale Geschützwerke `-` |
| POI | Poitouamie | FR | Manufacture nationale de chars de combat `-` | Manufacture d'escorteurs d'Owaeville `718 (1)` | Manufacture d'avions légers de Cularie `737 (3)` | Manufacture de véhicules militaires de Latarada `295 (2)` |
| PRO | Propania | EN | D.U.G.A. Array Mobile Armor Manufacturer `914 (1)` | Soutzic Escort Ship Manufacturer `164 (1)` | D.U.G.A. Array Multirole Aircraft Manufacturer `914 (1)` | Soutzic Infantry Equipment Manufacturer `164 (3)` |
| PSR | Frankfurr Social Republic | DE | Nationale Panzerwerke `-` | Nationale U-Boot-Werft `-` | Nationale Flugzeugwerke `-` | Nationale Geschützwerke `-` |
| PST | Republic of Pastrailia | EN | National MBT Manufacturer `-` | National Task Force Ship Manufacturer `-` | National Light Fighter Manufacturer `-` | National Support Equipment Manufacturer `-` |
| PUR | Purrßia | DE | Nationale Infanteriepanzerwerke `-` | Nationale U-Boot-Werft `-` | Nationale Mehrzweckflugzeugwerke `-` | Nationale Geschützwerke `-` |
| REC | Roquève-en-Calpes | FR | Manufacture nationale de blindés d'appui `-` | Manufacture d'escorteurs des Mosges `1472 (1)` | Manufacture nationale de chasseurs légers `-` | Manufacture de matériel de soutien de Pouldrezique `306 (2)` |
| SIS | Sugar Isles | EN | National Mobile Armor Manufacturer `-` | National Submarine Manufacturer `-` | National Light Fighter Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| UCE | Ucétie | FR | Manufacture de blindés d'appui de Lugédunume `1474 (1)` | Manufacture de navires d'escadre de Midi-Sunazure `303 (1)` | Manufacture d'avions légers de Midi-Viennadie `722 (1)` | Manufacture de canons de Lugédunume `1474 (3)` |
| UIS | Union of Independent States | EN | National MBT Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Bomber Manufacturer `-` | National Motorized Equipment Manufacturer `-` |
| ULA | Ultravisionary Loxian Authority | EN | Flux Towns MBT Manufacturer `869 (1)` | Nonik Task Force Ship Manufacturer `446 (1)` | National Naval Aircraft Manufacturer `-` | The Nest Support Equipment Manufacturer `879 (1)` |
| USR | Uststadt | DE | Panzerwerke Zentraloshien `930 (1)` | Nationale Geleitschiffwerft `-` | Nationale Mehrzweckflugzeugwerke `-` | Geschützwerke Zentraloshien `930 (1)` |
| VEL | Velardennes | FR | Manufacture nationale de blindés d'appui `-` | Manufacture de navires d'escadre de Fauraize `219 (1)` | Manufacture d'avions de Sedanne `296 (1)` | Manufacture de canons de Beurrioude `738 (3)` |
| WHA | Republic of West Harania | EN | Pidin Infantry Support Armor Manufacturer `853 (1)` | Koti Task Force Ship Manufacturer `855 (1)` | National Light Fighter Manufacturer `-` | Siina Motorized Equipment Manufacturer `856 (2)` |
| WMD | Watermasters' Domain | EN | National Mobile Armor Manufacturer `-` | National Escort Ship Manufacturer `-` | National Aircraft Manufacturer `-` | National Infantry Equipment Manufacturer `-` |
| YEP | Yeastri Protectorate | EN | National Tank Manufacturer `-` | National Escort Ship Manufacturer `-` | National Light Aircraft Manufacturer `-` | National Support Equipment Manufacturer `-` |
| YIN | Yinja | EN | Cancrigrad Tank Manufacturer `1327 (4)` | Yinvastopol Task Force Ship Manufacturer `266 (5)` | Yinvastopol Naval Aircraft Manufacturer `266 (3)` | Solonien Artillery Manufacturer `1319 (6)` |
