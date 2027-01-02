"""Product concept lexicon: what kind of product a buyer means, in English and Greek.

A concept is one kind of product -- "washing machine" -- with every ordinary name a
buyer or a feed uses for it, in English and in Greek, singular and plural. Each concept
belongs to exactly one mega category of the taxonomy deep packs, so the product rules
of that category (its `spec_fields` and `buying_priorities`) apply to it.

The lexicon holds only correctly spelled dictionary names. Misspellings, greeklish and
wrong-keyboard-layout text are recognised by `picwise_nlu.concept_understanding`, which
compares what the buyer typed against these names by sound and by edit distance. Listing
typo forms here would mean the system can only understand the mistakes someone thought
to write down.

`broader` links a narrower concept to the more general one it is a kind of: a robot
vacuum is a vacuum cleaner, a bicycle helmet is a helmet. A buyer who asks for a helmet
can be answered with bicycle helmets; a buyer who asks for a bicycle helmet cannot be
answered with motorcycle helmets. A kind named as another's may still be kept apart from
it when a buyer of the one does not want the other: "tyres" here are car tyres (their
names say so, "car tyres" and «λάστιχα αυτοκινήτου", and so does the site, which covers
"car tyres"), so motorcycle tyres are a kind of their own, not under them; hiking shoes
are shoes, not boots (the daily task of 2026-12-14: the quality meter found motorcycle
tyres among the first cards of "car tyres" and hiking shoes among those of "boots").

Forms that carry a buyer's preference ("wireless mouse", "cordless drill") are left out
on purpose: the preference must stay a filter the inventory is checked against, not be
absorbed into the product name.
"""
from __future__ import annotations

from dataclasses import dataclass
from difflib import get_close_matches
from functools import lru_cache

_MEGA = {
    "HA": "home_appliances_laundry_climate",
    "KI": "kitchen_cooking_household",
    "FU": "furniture_living_storage_smart_home",
    "PH": "phones_mobile_accessories",
    "CO": "computers_office_peripherals",
    "AV": "audio_video_gaming_cameras",
    "CP": "car_parts_service_maintenance",
    "TY": "tyres_wheels_car_accessories",
    "MO": "moto_bicycle_mobility_gear",
    "PT": "power_tools_workshop",
    "HT": "hand_tools_consumables_measuring",
    "GA": "garden_outdoor_repair_building",
    "HE": "health_wellness_safety_devices",
    "BE": "beauty_grooming_personal_care",
    "BK": "baby_kids_pets_sports_outdoor",
    "CL": "clothing_apparel_workwear",
    "FO": "footwear_shoes_sneakers_boots",
    "JW": "jewelry_watches_bags_fashion_accessories",
}


@dataclass(frozen=True)
class ProductConcept:
    concept_id: str
    mega_category_id: str
    english: tuple[str, ...]
    greek: tuple[str, ...]
    broader: tuple[str, ...] = ()
    # Names marked "~" in the table: read when a buyer types them, never trusted to
    # say what a feed product is. See `weak_forms` below.
    weak: tuple[str, ...] = ()

    @property
    def primary_english(self) -> str:
        return self.english[0] if self.english else ""


# A name written "~word" is a **weak form**: a real name of the product that is also
# an ordinary word in other products' names. A buyer who types it means the product
# ("cap" is a hat), but feed text that contains it usually does not ("Lens Cap 67mm" is
# not headwear, "Mirror Ball" is not a football, "Carplay Screen" is not a monitor).
# Weak forms are read from a query and ignored when classifying a feed product, where
# a wrong kind of product is the worst thing PicWise can do. A feed that really sells
# these kinds names them in its product type with the full word.
#
# concept id | mega | broader | English names | Greek names
_CONCEPT_TABLE = """
washing_machine|HA||washing machine,washing machines,washer,washers|πλυντήριο ρούχων,πλυντήρια ρούχων,πλυντήριο,πλυντήρια
tumble_dryer|HA||tumble dryer,tumble dryers,clothes dryer,clothes dryers|στεγνωτήριο,στεγνωτήρια,στεγνωτήριο ρούχων,στεγνωτήρια ρούχων
clothes_airer|HA||clothes airer,clothes airers,heated airer,heated airers,heated clothes airer,heated clothes airers,heated clothes dryer,heated clothes dryers,rotary airer,rotary airers,rotary washing line,rotary washing lines,~airer,~airers,clothes horse,clothes horses,clothes drying rack,clothes drying racks|απλώστρα,απλώστρες,ηλεκτρική απλώστρα,ηλεκτρικές απλώστρες
washer_dryer|HA||washer dryer,washer dryers|πλυντήριο στεγνωτήριο,πλυντήρια στεγνωτήρια,πλυντηριοστεγνωτήριο
dishwasher|HA||dishwasher,dishwashers|πλυντήριο πιάτων,πλυντήρια πιάτων
refrigerator|HA||fridge,fridges,refrigerator,refrigerators,fridge freezer,fridge freezers,~wine cooler,~wine coolers|ψυγείο,ψυγεία,ψυγειοκαταψύκτης,ψυγειοκαταψύκτες
freezer|HA||freezer,freezers,chest freezer,chest freezers|καταψύκτης,καταψύκτες
air_conditioner|HA||air conditioner,air conditioners,air conditioning unit,aircon|κλιματιστικό,κλιματιστικά
dehumidifier|HA||dehumidifier,dehumidifiers|αφυγραντήρας,αφυγραντήρες
humidifier|HA||humidifier,humidifiers,cool mist humidifier,cool mist humidifiers|υγραντήρας,υγραντήρες
air_curtain|HA||air curtain,air curtains,over door heater,over door heaters|αεροκουρτίνα
ventilation_unit|HA||ventilation unit,ventilation units,extract unit,extract units,whole house extract unit,whole house extract units,mev unit,mev units,whole house ventilation,whole house ventilations|μονάδα εξαερισμού
heat_recovery_unit|HA|ventilation_unit|heat recovery unit,heat recovery units,heat recovery ventilation unit,heat recovery ventilation units,mvhr,mvhrs,mvhr unit,mvhr units,single room heat recovery unit,single room heat recovery units,heat recovery ventilation|μονάδα ανάκτησης θερμότητας
piv_unit|HA|ventilation_unit|piv unit,piv units,piv fan,piv fans,positive input ventilation,positive input ventilation unit,positive input ventilation units|μονάδα αερισμού
air_purifier|HA||air purifier,air purifiers|καθαριστής αέρα,καθαριστές αέρα,ιονιστής
fire_pit|GA||fire pit,fire pits,firepit,firepits,fire bowl,fire bowls,chiminea,chimineas,fire bowl,fire bowls|εστία φωτιάς,εστίες φωτιάς
sauna|GA||sauna,saunas,outdoor sauna,outdoor saunas,infrared sauna,infrared saunas,sauna cabin,sauna cabins|σάουνα,σάουνες
heater|HA||heater,heaters,electric heater,electric heaters,electric fire,electric fires,electric fireplace,electric fireplaces,fireplace,fireplaces,fireplace stove,fireplace stoves,log burner,log burners,wood burner,wood burners|θερμάστρα,θερμάστρες,καλοριφέρ λαδιού,αερόθερμο,τζάκι,ηλεκτρικό τζάκι
radiator|HA|heater|radiator,radiators,radiator heater,radiator heaters,designer radiator,designer radiators,vertical radiator,vertical radiators,towel radiator,towel radiators,oil filled radiator,oil filled radiators|καλοριφέρ
cooker_hood|HA||cooker hood,cooker hoods,extractor hood,extractor hoods,range hood,range hoods,kitchen extractor,kitchen extractors,kitchen extractor fan,kitchen extractor fans,cooker extractor,cooker extractors,cooker extractor fan,cooker extractor fans,chimney hood,chimney hoods|απορροφητήρας,απορροφητήρες
fan|HA||fan,fans,electric fan,pedestal fan,pedestal fans,floor fan,floor fans|ανεμιστήρας,ανεμιστήρες
tower_fan|HA|fan|tower fan,tower fans|ανεμιστήρας κολώνα,ανεμιστήρες κολώνα
desk_fan|HA|fan|desk fan,desk fans,table fan,table fans|επιτραπέζιος ανεμιστήρας,επιτραπέζιοι ανεμιστήρες
ceiling_fan|HA|fan|ceiling fan,ceiling fans,ceiling fan light,ceiling fan lights,ceiling fan with light,ceiling fans with lights,ceiling light fan,ceiling light fans,fan light,fan lights,fan with light,fans with lights|ανεμιστήρας οροφής,ανεμιστήρες οροφής
ventilation_fan|HA|fan|ventilation fan,ventilation fans,exhaust fan,exhaust fans,exhaust axial fan,duct fan,duct fans,ducted fan,ducted fans,inline fan,inline fans,in line fan,in line fans,axial fan,axial fans,plate fan,plate fans,roof fan,roof fans,acoustic fan,acoustic fans,silenced fan,silenced fans,centrifugal fan,centrifugal fans,mixed flow fan,mixed flow fans|ανεμιστήρας εξαερισμού,ανεμιστήρες εξαερισμού
extractor_fan|HA|ventilation_fan|extractor fan,extractor fans,extract fan,extract fans,extraction fan,extraction fans,bathroom fan,bathroom fans,shower fan,shower fans,bathroom extractor,bathroom extractors|εξαεριστήρας,εξαεριστήρες
heat_pump|HA||heat pump,heat pumps|αντλία θερμότητας,αντλίες θερμότητας
water_heater|HA||water heater,water heaters,boiler,immersion heater|θερμοσίφωνας,θερμοσίφωνες,ηλιακός θερμοσίφωνας,λέβητας
vacuum_cleaner|HA||vacuum cleaner,vacuum cleaners,vacuum,vacuums,hoover|ηλεκτρική σκούπα,ηλεκτρικές σκούπες,σκούπα,σκούπες
robot_vacuum|HA|vacuum_cleaner|robot vacuum,robot vacuums,robot vacuum cleaner,robot vacuum cleaners,robotic vacuum|σκούπα ρομπότ,σκούπες ρομπότ,ρομπότ σκούπα
steam_mop|HA||steam mop,steam cleaner,steam cleaners|ατμοκαθαριστής,σφουγγαρίστρα ατμού
carpet_cleaner|HA||carpet cleaner,carpet cleaners,carpet washer,carpet washers,carpet shampooer,carpet shampooers|καθαριστής χαλιών
iron|HA||iron,steam iron,clothes iron,steam generator iron|σίδερο,σίδερα,σίδερο ατμού,σύστημα σιδερώματος
coffee_machine|KI||coffee machine,coffee machines,coffee maker,coffee makers,espresso machine,espresso machines,coffee machine coffee grinder,coffee machine burr coffee grinder,coffee machine and coffee grinder,coffee machine and burr coffee grinder|καφετιέρα,καφετιέρες,μηχανή καφέ,μηχανές καφέ,μηχανή εσπρέσο,καφετιέρα φίλτρου
moka_pot|KI||moka pot,moka pots,stovetop espresso maker,stovetop espresso makers,stove top espresso maker,stove top espresso makers,stovetop coffee maker,stovetop coffee makers,coffee percolator,coffee percolators,~percolator,~percolators,espresso pot,espresso pots|μπρίκι εσπρέσο,καφετιέρα μόκα
cafetiere|KI||cafetiere,cafetieres,french press,french presses|καφετιέρα french press,καφετιέρες french press
microwave|KI||microwave,microwaves,microwave oven,microwave ovens|φούρνος μικροκυμάτων,φούρνοι μικροκυμάτων,μικροκύματα
oven|KI||oven,ovens,built in oven|φούρνος,φούρνοι,εντοιχιζόμενος φούρνος
cooker|KI||cooker,cookers,~stove,range cooker|κουζίνα,κουζίνες,ηλεκτρική κουζίνα,ηλεκτρικές κουζίνες
hob|KI||hob,hobs,cooktop,induction hob,~hot plate,~hot plates,~hotplate,~hotplates|εστία,εστίες,επαγωγική εστία
air_fryer|KI||air fryer,air fryers,air fryer oven,air fryer ovens|φριτέζα αέρος,φριτέζες αέρος,φριτέζα αέρα,φριτέζα χωρίς λάδι
deep_fryer|KI||deep fryer,deep fryers|φριτέζα,φριτέζες
mixer|KI||~mixer,~mixers,stand mixer,hand mixer,food mixer,~electric whisk,~electric whisks|μίξερ,κουζινομηχανή,κουζινομηχανές
hand_blender|KI||hand blender,immersion blender,stick blender|μίνι πίμερ,ραβδομπλέντερ
blender|KI||blender,blenders,~smoothie maker,~smoothie makers|μπλέντερ
mixer_grinder|KI||mixer grinder,mixer grinders,wet and dry grinder,wet and dry grinders,wet dry grinder,wet dry grinders|μύλος μπαχαρικών
food_processor|KI||food processor,food processors,food chopper,food choppers,mini chopper,mini choppers,multi chopper,multi choppers,electric chopper,electric choppers,vegetable chopper,vegetable choppers|πολυμίξερ
toaster|KI||toaster,toasters|φρυγανιέρα,φρυγανιέρες
sandwich_toaster|KI||sandwich toaster,sandwich toasters,sandwich maker,sandwich makers,toastie maker,toastie makers,sandwich press,sandwich presses,panini press,panini presses|τοστιέρα,τοστιέρες
kettle|KI||kettle,kettles,electric kettle|βραστήρας,βραστήρες
juicer|KI||juicer,juicers,citrus press|αποχυμωτής,αποχυμωτές,στίφτης
cookware|KI||pan,pans,~pot,~pots,cooking pot,cooking pots,stock pot,stock pots,saucepan,saucepans,cookware set,cookware sets,casserole dish,casserole dishes,casserole pot,casserole pots,casserole set,casserole sets,~casserole,~casseroles,~cookware,~pots and pans,~pots pans,~pan and pot,~pans and pots|κατσαρόλα,κατσαρόλες,σετ μαγειρικών σκευών
frying_pan|KI|cookware|frying pan,frying pans,fry pan,fry pans,frypan,frypans,skillet,skillets|τηγάνι,τηγάνια
wok|KI|cookware|wok,woks|γουόκ
pressure_cooker|KI||pressure cooker,pressure cookers,~multi cooker,~multi cookers,~multicooker,~multicookers|χύτρα ταχύτητας,χύτρες ταχύτητας,χύτρα
rice_cooker|KI||rice cooker,rice cookers|συσκευή για ρύζι,συσκευές για ρύζι
slow_cooker|KI||slow cooker,slow cookers|συσκευή αργού μαγειρέματος,συσκευές αργού μαγειρέματος
kitchen_scale|KI||kitchen scale,kitchen scales|ζυγαριά κουζίνας
office_chair|FU|chair|office chair,office chairs,computer chair,computer chairs,desk chair|καρέκλα γραφείου,καρέκλες γραφείου,καρέκλα υπολογιστή,πολυθρόνα γραφείου
kneeling_chair|FU|chair|kneeling chair,kneeling chairs,kneeling stool,kneeling stools,posture chair,posture chairs|καρέκλα γονατίσματος
nursing_chair|FU|chair|nursing chair,nursing chairs,nursery chair,nursery chairs,glider chair,glider chairs,breastfeeding chair,breastfeeding chairs|πολυθρόνα θηλασμού
chair|FU||chair,chairs,armchair,armchairs,recliner,recliners,accent chair,accent chairs|καρέκλα,καρέκλες
chaise_longue|FU|chair|chaise longue,chaise longues,chaise lounge,chaise lounges|σεζλόνγκ εσωτερικού χώρου,ανάκλιντρο
desk|FU||desk,desks,computer desk,office desk,computer table,computer tables,study table,study tables,writing table,writing tables,~bureau,~bureaus|γραφείο υπολογιστή,γραφεία υπολογιστή,γραφείο,γραφεία
sofa|FU||sofa,sofas,couch,settee|καναπές,καναπέδες
sofa_bed|FU|sofa|sofa bed,sofa beds,chair bed,chair beds,chairbed,chairbeds,~futon,~futons|καναπές κρεβάτι,καναπέδες κρεβάτι
sofa_cover|FU||sofa cover,sofa covers,sofa slipcover,sofa slipcovers,slipcover,slipcovers,couch cover,couch covers,settee cover,settee covers,armchair cover,armchair covers,chair cover,chair covers,dining chair cover,dining chair covers|κάλυμμα καναπέ,καλύμματα καναπέ
bed|FU||bed,beds,bed frame,bed frames,divan,divans,divan bed,divan beds,divan base,divan bases,bedstead,bedsteads,bed base,bed bases,day bed,day beds,daybed,daybeds|κρεβάτι,κρεβάτια
mid_sleeper|FU|bed|mid sleeper,mid sleepers,midsleeper,midsleepers,mid sleeper bed,mid sleeper beds,midsleeper bed,midsleeper beds|υπερυψωμένο κρεβάτι
high_sleeper|FU|bed|high sleeper,high sleepers,highsleeper,highsleepers,high sleeper bed,high sleeper beds,highsleeper bed,highsleeper beds,loft bed,loft beds|κρεβάτι σοφίτα
mattress|FU||mattress,mattresses|στρώμα,στρώματα
caravan_mattress|FU|mattress|caravan mattress,caravan mattresses,static caravan mattress,static caravan mattresses,campervan mattress,campervan mattresses,motorhome mattress,motorhome mattresses,boat mattress,boat mattresses,truck mattress,truck mattresses,lorry mattress,lorry mattresses|στρώμα τροχόσπιτου,στρώματα τροχόσπιτου,στρώμα φορτηγού,στρώμα σκάφους
mattress_topper|FU||mattress topper,mattress toppers,caravan mattress topper,caravan mattress toppers,static caravan mattress topper,static caravan mattress toppers,motorhome mattress topper,motorhome mattress toppers,campervan mattress topper,campervan mattress toppers,boat mattress topper,boat mattress toppers,truck mattress topper,truck mattress toppers,lorry mattress topper,lorry mattress toppers,foam topper,foam toppers,memory foam topper,memory foam toppers,bed topper,bed toppers|ανώστρωμα,ανωστρώματα
wardrobe|FU||wardrobe,wardrobes,armoire,armoires,~closet,~closets,wardrobe cabinet,wardrobe cabinets,wardrobe storage cabinet,wardrobe storage cabinets|ντουλάπα,ντουλάπες
shelving|FU||shelving unit,shelving units,shelf,shelves,shelving|ραφιέρα,ραφιέρες,ράφι,ράφια
wall_shelf|FU|shelving|wall shelf,wall shelves,floating shelf,floating shelves,picture ledge,picture ledges,wall mounted shelf,wall mounted shelves|ράφι τοίχου,ράφια τοίχου
bookcase|FU|shelving|bookcase,bookcases,~bookshelf,~bookshelves,bookcase cabinet,bookcase cabinets,bookcase storage cabinet,bookcase storage cabinets|βιβλιοθήκη,βιβλιοθήκες
table|FU||table,tables,vanity desk,vanity desks,vanity table,vanity tables,makeup table,makeup tables,make up table,make up tables,makeup desk,makeup desks,make up desk,make up desks,dining set,dining sets,dining table set,dining table sets,dining room set,dining room sets|τραπέζι,τραπέζια,τραπεζάκι,τραπεζαρία
bedside_table|FU||bedside table,bedside drawer,bedside drawers,bedside tables,bed side table,bed side tables,bedside cabinet,bedside cabinets,bed side cabinet,bed side cabinets,bedside chest,bedside chests,bedside,bedsides,nightstand,nightstands,night stand,night stands,bedside storage cabinet,bedside storage cabinets|κομοδίνο,κομοδίνα
sideboard|FU||sideboard,sideboards,sideboard cabinet,sideboard cabinets,sideboard storage cabinet,sideboard storage cabinets,buffet cabinet,buffet cabinets,credenza,credenzas|μπουφές,μπουφέδες
chest_of_drawers|FU||chest of drawers,chests of drawers,drawer chest,drawer chests,tallboy,tallboys,dressers,~dresser,set of drawers,set of drawerses,~chest drawer,~chest drawers,~tall boy,~tall boys,~bedroom drawer,~bedroom drawers,~drawers|συρταριέρα,συρταριέρες
coat_stand|FU||coat stand,coat stands,coat rack,coat racks,hat stand,hat stands,hall stand,hall stands,coat tree,coat trees|καλόγερος ρούχων,καλόγεροι ρούχων
shoe_storage|FU||shoe rack,shoe racks,shoe cabinet,shoe cabinets,shoe cupboard,shoe cupboards,~shoe storage,shoe storage cabinet,shoe storage cabinets,shoe storage cupboard,shoe storage cupboards|παπουτσοθήκη,παπουτσοθήκες
filing_cabinet|FU||filing cabinet,filing cabinets,file cabinet,file cabinets,filing storage cabinet,filing storage cabinets,file storage cabinet,file storage cabinets|αρχειοθήκη,αρχειοθήκες
display_cabinet|FU||display cabinet,display cabinets,china cabinet,china cabinets,display storage cabinet,display storage cabinets,display unit,display units,glazed cabinet,glazed cabinets|βιτρίνα,βιτρίνες
room_divider|FU||room divider,room dividers,room divider screen,room divider screens,folding screen,folding screens,screen divider|παραβάν
storage_cabinet|FU||storage cabinet,storage cabinets,drinks cabinet,drinks cabinets,cocktail cabinet,cocktail cabinets,storage cupboard,storage cupboards,~cabinet,~cabinets,~cupboard,~cupboards,bar cabinet,bar cabinets,home bar cabinet,home bar cabinets,wine cabinet,wine cabinets|ντουλάπι,ντουλάπια
drinks_trolley|FU||drinks trolley,drinks trolleys,bar cart,bar carts,serving trolley,serving trolleys,kitchen trolley,kitchen trolleys,hostess trolley,hostess trolleys|τρόλεϊ ποτών
blanket_box|FU||blanket box,blanket boxes,ottoman box,ottoman boxes,ottoman storage box,ottoman storage boxes|μπαούλο,μπαούλα
underbed_storage|FU||under bed storage box,under bed storage boxes,underbed storage box,underbed storage boxes,under bed box,under bed boxes,underbed box,underbed boxes,under bed storage drawer,under bed storage drawers,underbed storage drawer,underbed storage drawers,~under bed storage,~underbed storage,~under bed drawer,~under bed drawers,~underbed drawer,~underbed drawers|κουτί κάτω από το κρεβάτι
kitchen_unit|FU||kitchen cabinet,kitchen cabinets,kitchen cupboard,kitchen cupboards,kitchen unit,kitchen units,kitchen base unit,kitchen base units,kitchen wall unit,kitchen wall units|ντουλάπι κουζίνας,ντουλάπια κουζίνας
bathroom_cabinet|FU||bathroom cabinet,bathroom cabinets,bathroom storage cabinet,bathroom storage cabinets,vanity unit,vanity units,bathroom vanity unit,bathroom vanity units,bathroom mirror cabinet,bathroom mirror cabinets,mirror cabinet,mirror cabinets,mirrored bathroom cabinet,mirrored bathroom cabinets,medicine cabinet,medicine cabinets|ντουλάπι μπάνιου,ντουλάπια μπάνιου
tv_stand|FU||tv stand,tv stands,tv unit,tv units,tv cabinet,tv cabinets,television stand,television stands,media unit,media units,entertainment unit,entertainment units,entertainment center,entertainment centers,tv table,tv tables,tv bench,tv benches,tv console,tv consoles,television unit,television units,television cabinet,television cabinets,entertainment stand,entertainment stands,tv corner stand,tv corner stands,corner tv stand,corner tv stands,corner tv unit,corner tv units,tv storage cabinet,tv storage cabinets,tv storage unit,tv storage units|έπιπλο τηλεόρασης,έπιπλα τηλεόρασης
bench|FU||dining bench,dining benches,storage bench,storage benches,hallway bench,hallway benches,entryway bench,entryway benches,shoe bench,shoe benches,shoe storage bench,upholstered bench,upholstered benches,~bench,~benches|παγκάκι,παγκάκια
stool|FU||bar stool,bar stools,barstool,barstools,counter stool,counter stools,kitchen stool,kitchen stools,breakfast stool,breakfast stools,breakfast bar stool,breakfast bar stools,breakfast bar chair,breakfast bar chairs,kitchen bar stool,kitchen bar stools,~dressing table stool,~dressing table stools,dressing stool,dressing stools,vanity stool,vanity stools,storage stool,storage stools,~stool,~stools|σκαμπό,σκαμπό μπαρ
footstool|FU||footstool,footstools,foot stool,foot stools,pouffe,pouffes,foot rest,foot rests,footrest,footrests,storage ottoman,storage ottomans,~ottoman,~ottomans,pouf,poufs|υποπόδιο,υποπόδια
headboard|FU||headboard,headboards|κεφαλάρι κρεβατιού,κεφαλάρια κρεβατιού
bean_bag|FU||bean bag,bean bags,beanbag,beanbags,bean bag chair,bean bag chairs,beanbag chair,beanbag chairs,bean bag armchair,bean bag armchairs,beanbag armchair,beanbag armchairs|πουφ,πουφ πολυθρόνα
lamp|FU||lamp,lamps,desk lamp,ceiling light,ceiling lights,pendant light,pendant lights,wall light,wall lights,chandelier,chandeliers,light fitting,light fittings,light fixture,light fixtures,lighting fixture,lighting fixtures,downlight,downlights,spotlight,spotlights,floodlight,floodlights,flood light,flood lights,uplighter,uplighters,wall lantern,wall lanterns,picture light,picture lights,step light,step lights,~cabinet light,~cabinet lights,~cupboard light,~cupboard lights,security light,security lights,night light,night lights,track light,track lights,~outdoor light,~outdoor lights,~garden light,~garden lights,~exterior light,~exterior lights,~bathroom light,~bathroom lights,~kitchen light,~kitchen lights,~bedroom light,~bedroom lights,~living room light,~living room lights,~dining room light,~dining room lights,~hallway light,~hallway lights,~solar light,~solar lights,~led light,~led lights,~hanging light,~hanging lights,~light pendant,~light pendants,~ceiling pendant,~ceiling pendants,~ceiling lighting,~wall lighting,~pendant lighting,~outdoor lighting,~garden lighting,~bathroom lighting,~kitchen lighting,~bedroom lighting,~living room lighting,~dining room lighting,~hallway lighting,~led lighting,~desk light,~desk lights,~bedside light,~bedside lights,~reading light,~reading lights,~flush light,~flush lights,~island light,~island lights,spot light,spot lights,~strip light,~strip lights,~hall light,~hall lights,~landing light,~landing lights,~porch light,~porch lights,~cupboard lighting,~cabinet lighting,~track lighting,pendant lighting,ceiling lighting,wall lighting,post light,post lights,post lantern,post lanterns,deck light,deck lights,ground light,ground lights,spike light,spike lights,stake light,stake lights,bollard light,bollard lights,bulkhead light,bulkhead lights,shaver light,shaver lights,~recessed light,~recessed lights,~recessed lighting,~mirror light,~mirror lights,~mirror lamp,~mirror lamps,~lantern,~lanterns,~outdoor lantern,~outdoor lanterns,~garden lantern,~garden lanterns,~solar lantern,~solar lanterns,~led strip,~led strips,~led strip light,~led strip lights|φωτιστικό,φωτιστικά,πορτατίφ,φωτιστικό οροφής
string_lights|FU||string light,string lights,fairy light,fairy lights,christmas tree light,christmas tree lights,christmas light,christmas lights,xmas light,xmas lights,xmas tree light,xmas tree lights,festoon light,festoon lights,icicle light,icicle lights,cluster light,cluster lights,curtain lights,rope lights,net lights,twinkle lights,~curtain light,~rope light,~net light|λαμπάκια,χριστουγεννιάτικα λαμπάκια
light_bulb|FU||light bulb,light bulbs,led bulb,smart bulb,~bulb,~bulbs|λάμπα,λάμπες,λαμπτήρας,λαμπτήρες
smart_plug|FU||smart plug,smart plugs|έξυπνη πρίζα,έξυπνες πρίζες
smartphone|PH||smartphone,smartphones,smart phone,smart phones,android phone,android phones,galaxy phone,galaxy phones,~5g phone,~5g phones,~5g mobile phone,~5g mobile phones,~iphone,~iphones|σμαρτφόν,έξυπνο κινητό,έξυπνα κινητά
mobile_phone|PH||mobile phone,mobile phones,cell phone,cell phones,phone,phones,basic phone,basic phones,feature phone,feature phones,flip phone,flip phones,big button phone,big button phones,senior phone,senior phones|κινητό,κινητά,κινητό τηλέφωνο,κινητά τηλέφωνα,τηλέφωνο,απλό κινητό,απλά κινητά
desk_phone|PH||desk phone,conference phone,conference phones,desk phones,office phone,office phones,landline phone,landline phones|σταθερό τηλέφωνο,σταθερά τηλέφωνα,τηλέφωνο γραφείου
ip_phone|PH|desk_phone|ip phone,ip phones,voip phone,voip phones,sip phone,sip phones|τηλέφωνο ip,τηλέφωνα ip
cordless_phone|PH|desk_phone|cordless phone,cordless phones,cordless telephone,cordless telephones,dect phone,dect phones,dect telephone,dect telephones,~home phone,~home phones,~house phone,~house phones,~home telephone,~home telephones,~house telephone,~house telephones,~landline,~landlines,~telephone,~telephones|ασύρματο τηλέφωνο,ασύρματα τηλέφωνα
speakerphone|PH|desk_phone|speakerphone,speakerphones,speaker phone,speaker phones,conference speaker,conference speakers,conference speakerphone,conference speakerphones|ηχείο συνδιάσκεψης
power_bank|PH||power bank,power banks,powerbank,portable charger,external battery|εξωτερική μπαταρία,εξωτερικές μπαταρίες,φορητή μπαταρία,φορητός φορτιστής,πάουερ μπανκ
phone_charger|PH||charger,chargers,phone charger,wall charger,usb charger,power adapter,power adapters,ac adapter,ac adapters|φορτιστής,φορτιστές,φορτιστής κινητού
wireless_charger|PH|phone_charger|wireless charger,wireless chargers,charging pad|ασύρματος φορτιστής,ασύρματοι φορτιστές
cable|PH||cable,cables|καλώδιο,καλώδια
charging_cable|PH|cable|charging cable,charging cables,charge cable,charge cables,charger cable,charger cables,phone charger cable,phone charger cables,usb charger cable,usb charger cables,usb cable,usb cables,usb c cable,usb c cables,type c cable,type c cables,lightning cable,lightning cables,iphone cable,iphone cables|καλώδιο φόρτισης,καλώδια φόρτισης
phone_case|PH||phone case,phone cases,mobile phone case,mobile phone cases,cell phone case,cell phone cases,smartphone case,smartphone cases,case,~cover,phone cover|θήκη κινητού,θήκες κινητού,θήκη,θήκες
screen_protector|PH||screen protector,screen protectors,screen back protector,screen back protectors,tempered glass|προστασία οθόνης,προστατευτικό οθόνης,τζαμάκι
car_phone_holder|PH||car phone holder,car phone mount,phone holder|βάση κινητού αυτοκινήτου,βάση κινητού
smartwatch|PH|watch|smartwatch,smartwatches,smart watch,fitness tracker,fitness trackers,~apple watch,~apple watches,fitness watch,fitness watches,~fitbit,~fitbits,smart watches|έξυπνο ρολόι,έξυπνα ρολόγια
laptop|CO||laptop,laptops,notebook computer,notebook computers,~macbook,~macbooks,~mac book,~mac books,~chromebook,~chromebooks|λάπτοπ,φορητός υπολογιστής,φορητοί υπολογιστές,φορητό
desktop_pc|CO||desktop pc,desktop pcs,desktop computer,desktop computers,workstation,workstations,~desktop,~pc,~computer,~computers|υπολογιστής,υπολογιστές,σταθερός υπολογιστής,κομπιούτερ,σταθμός εργασίας,σταθμοί εργασίας
barebone_pc|CO|desktop_pc|barebone pc,barebone pcs,barebones pc,barebones pcs,barebone,barebones,barebone mini pc,barebones mini pc|υπολογιστής barebone
monitor|CO||monitor,monitors,computer monitor,computer monitors,pc monitor,pc monitors,pc screen,pc screens,computer screen,computer screens,~screen|οθόνη υπολογιστή,οθόνες υπολογιστή,οθόνη,οθόνες,μόνιτορ
monitor_arm|CO||monitor arm,monitor arms,monitor mount,monitor mounts,monitor stand,monitor stands,monitor riser,monitor risers,monitor bracket,monitor brackets|βραχίονας οθόνης,βάση οθόνης
printer|CO||printer,printers,multifunction printer,multifunction printers,all in one printer|εκτυπωτής,εκτυπωτές,πολυμηχάνημα,πολυμηχανήματα
label_printer|CO||label printer,label printers,label maker,label makers|ετικετογράφος,ετικετογράφοι,εκτυπωτής ετικετών
receipt_printer|CO||receipt printer,receipt printers,pos printer,pos printers,ticket printer,ticket printers,till printer,till printers|εκτυπωτής αποδείξεων,εκτυπωτές αποδείξεων
card_printer|CO||card printer,card printers,id card printer,id card printers,plastic card printer,plastic card printers|εκτυπωτής καρτών,εκτυπωτές καρτών
large_format_printer|CO||large format printer,large format printers,wide format printer,wide format printers|εκτυπωτής μεγάλου μεγέθους,εκτυπωτές μεγάλου μεγέθους
toner|CO||toner,toners,toner cartridge,toner cartridges|τόνερ
ink_cartridge|CO||ink cartridge,ink cartridges,printer ink,ink,printer cartridge,printer cartridges,printer ink cartridge,printer ink cartridges|μελάνι,μελάνια,μελάνι εκτυπωτή,μελάνια εκτυπωτή,φυσίγγιο μελανιού,αμπούλα,αμπούλες
router|CO||router,routers,wifi router,network router,network routers,modem router,modem routers|ρούτερ
modem|CO||modem,modems|μόντεμ
access_point|CO||access point,access points,wireless access point,wireless access points,wifi access point,wifi access points|σημείο πρόσβασης,σημεία πρόσβασης
firewall|CO||firewall,firewalls,hardware firewall,hardware firewalls,network firewall,network firewalls|τείχος προστασίας
server|CO||server,servers,rack server,rack servers,tower server,tower servers,console server,console servers|διακομιστής,διακομιστές
memory_card|CO||memory card,memory cards,sd card,sd cards,micro sd card,micro sd cards,microsd card,microsd cards,compactflash card,compactflash cards,~microsd,~microsds,~micro sd,~micro sds|κάρτα μνήμης,κάρτες μνήμης
card_reader|CO||card reader,card readers,memory card reader,memory card readers,sd card reader,sd card readers|αναγνώστης καρτών,αναγνώστες καρτών
battery|CO||household battery,household batteries,rechargeable battery,rechargeable batteries,alkaline battery,alkaline batteries,aa battery,aa batteries,aaa battery,aaa batteries,~battery,~batteries|επαναφορτιζόμενη μπαταρία,επαναφορτιζόμενες μπαταρίες,αλκαλική μπαταρία,αλκαλικές μπαταρίες
pen|CO||ballpoint pen,ballpoint pens,ballpoint,ballpoints,gel pen,gel pens,rollerball pen,rollerball pens,fountain pen,fountain pens,~pen,~pens|στυλό,στιλό
marker|CO||marker,markers,marker pen,marker pens,permanent marker,permanent markers,whiteboard marker,whiteboard markers,highlighter,highlighters|μαρκαδόρος,μαρκαδόροι,υπογραμμιστής,υπογραμμιστές
folder|CO||folder,folders,ring binder,ring binders,lever arch file,lever arch files,document folder,document folders|ντοσιέ,φάκελος εγγράφων,φάκελοι εγγράφων,κλασέρ
network_switch|CO||network switch,network switches,ethernet switch,ethernet switches,gigabit switch,gigabit switches,poe switch,poe switches,managed switch,managed switches,unmanaged switch,unmanaged switches|μεταγωγέας δικτύου,μεταγωγείς δικτύου,switch δικτύου
media_converter|CO||media converter,media converters,fibre media converter,fibre media converters,fiber media converter,fiber media converters|μετατροπέας μέσων,μετατροπείς μέσων
network_card|CO||network card,network cards,network interface card,network interface cards|κάρτα δικτύου,κάρτες δικτύου
bluetooth_adapter|CO||bluetooth adapter,bluetooth adapters,bluetooth dongle,bluetooth dongles,usb bluetooth adapter,usb bluetooth adapters,usb bluetooth dongle,usb bluetooth dongles,bluetooth usb adapter,bluetooth usb adapters|αντάπτορας bluetooth
transceiver_module|CO||transceiver module,transceiver modules,network transceiver,network transceivers,sfp module,sfp modules,sfp transceiver,sfp transceivers,optical transceiver,optical transceivers,~transceiver|πομποδέκτης δικτύου,πομποδέκτες δικτύου,πομποδέκτης sfp
mobile_hotspot|CO||mobile hotspot,mobile hotspots,mobile wifi hotspot,mobile wifi hotspots,portable hotspot,portable hotspots,4g hotspot,4g hotspots,5g hotspot,5g hotspots,mifi|φορητό hotspot,φορητά hotspot
network_bridge|CO||network bridge,network bridges,wireless bridge,wireless bridges|γέφυρα δικτύου,γέφυρες δικτύου,ασύρματη γέφυρα,ασύρματες γέφυρες
software|CO||security software,antivirus software,antivirus,networking software,office software,operating system,operating systems|λογισμικό προστασίας,αντιικό πρόγραμμα,λειτουργικό σύστημα
keyboard|CO||keyboard,keyboards,~keyboard and mouse,~keyboard mouse set,~keyboard mouse combo,~keyboard and mouse set,~keyboard and mouse sets,~keyboard and mouse combo,~keyboard and mouse combos,~mouse and keyboard,~mouse and keyboard set,~mouse and keyboard sets|πληκτρολόγιο,πληκτρολόγια
numeric_keypad|CO||numeric keypad,numeric keypads,numpad,numpads|αριθμητικό πληκτρολόγιο,αριθμητικά πληκτρολόγια
mouse|CO||mouse,mice,computer mouse|ποντίκι,ποντίκια
webcam|CO||webcam,webcams,web camera,web cam|κάμερα υπολογιστή,κάμερες υπολογιστή,κάμερα web
scanner|CO||scanner,scanners,document scanner,document scanners,barcode scanner,barcode scanners,barcode reader,barcode readers,bar code reader,bar code readers,bar code scanner,bar code scanners|σαρωτής,σαρωτές,σκάνερ
storage_drive|CO||external hard drive,external hard drives,hard drive,hard drives,internal hard drive,internal hard drives,ssd,ssds,solid state drive,solid state drives,~hdd,~hdds,hard disk,hard disks,hard disk drive,hard disk drives,~external drive,~external drives|σκληρός δίσκος,εξωτερικός σκληρός δίσκος
usb_flash_drive|CO||usb stick,usb sticks,usb flash drive,usb flash drives,flash drive,flash drives,pen drive,pen drives,memory stick,memory sticks,thumb drive,thumb drives,usb drive,usb drives|στικάκι,στικάκια,φλασάκι,φλασάκια
docking_station|CO||docking station,docking stations,dock,docks,laptop dock,laptop docks,port replicator,port replicators,usb hub|βάση σύνδεσης
television|AV||tv,tvs,television,televisions,smart tv,~telly,~tellys,~tellies|τηλεόραση,τηλεοράσεις
tv_bracket|AV||tv bracket,tv brackets,tv wall bracket,tv wall brackets,tv wall mount,tv wall mounts,tv mount,tv mounts|βάση τηλεόρασης
digital_signage|AV||digital signage,digital signage display,digital signage displays,signage display,signage displays,digital sign,digital signs,public display,public displays|οθόνη ψηφιακής σήμανσης,οθόνες ψηφιακής σήμανσης
speaker|AV||speaker,speakers,bluetooth speaker,portable speaker|ηχείο,ηχεία
walkie_talkie|AV||walkie talkie,walkie talkies,two way radio,two way radios|γουόκι τόκι,ασύρματος πομποδέκτης,ασύρματοι πομποδέκτες
soundbar|AV||soundbar,soundbars,sound bar|μπάρα ήχου
headphones|AV||headphones,headphone,headset,headsets,earphones,earbuds,~airpod,~airpods|ακουστικά,ακουστικό,ακουστικά κεφαλής,ψείρες
game_console|AV||games console,game console,gaming console,games consoles,game consoles,video game console,video game consoles,~console,~consoles|κονσόλα,κονσόλες,κονσόλα παιχνιδιών
ps5_console|AV|game_console|ps5 console,ps5 consoles|κονσόλα ps5
ps4_console|AV|game_console|ps4 console,ps4 consoles|κονσόλα ps4
xbox_console|AV|game_console|xbox console,xbox consoles,xbox series console,xbox series consoles,xbox one console,xbox one consoles|κονσόλα xbox
switch_console|AV|game_console|switch console,switch consoles,nintendo switch console,nintendo switch consoles|κονσόλα nintendo switch
switch_2_console|AV|game_console|switch 2 console,switch 2 consoles,switch2 console,switch2 consoles|κονσόλα switch 2
console_case|AV||switch case,switch cases,nintendo switch case,nintendo switch cases,switch carry case,switch carry cases,switch travel case,switch2 case,switch2 cases,steam deck case|θήκη switch
racing_wheel|AV|game_controller|racing wheel,racing wheels,gaming wheel,gaming wheels,gaming steering wheel,gaming steering wheels,steering wheel,steering wheels|τιμονιέρα
game_controller|AV||~controller,~controllers,gamepad,game controller,game controllers,gaming controller,gaming controllers,gamepads,dualsense,dualsense controller,dualsense controllers,dualshock,dualshock controller,joy con,joy cons,joycon,joycons,fight stick,fighting stick,arcade stick,split pad|χειριστήριο,χειριστήρια
flight_stick|AV|game_controller|flight stick,flight sticks,flightstick,flightsticks,joystick,joysticks|μοχλός πτήσης,χειριστήριο πτήσης
video_game|AV||video game,video games,guitar hero,video game software,console game,console games,videogame,videogames,computer game,computer games|βιντεοπαιχνίδι,βιντεοπαιχνίδια,ηλεκτρονικό παιχνίδι,ηλεκτρονικά παιχνίδια
ps5_game|AV|video_game|ps5 game,ps5 games|παιχνίδι ps5,παιχνίδια ps5
ps4_game|AV|video_game|ps4 game,ps4 games|παιχνίδι ps4,παιχνίδια ps4
xbox_game|AV|video_game|xbox game,xbox games|παιχνίδι xbox,παιχνίδια xbox
xbox_series_game|AV|xbox_game|xbox series game,xbox series games|παιχνίδια xbox series x
xbox_one_game|AV|xbox_game|xbox one game,xbox one games|παιχνίδια xbox one
switch_game|AV|video_game|switch game,switch games,nintendo switch game,nintendo switch games|παιχνίδια nintendo switch,παιχνίδια switch
switch_2_game|AV|video_game|switch 2 game,switch 2 games,switch2 game,switch2 games|παιχνίδια switch 2
pc_game|AV|video_game|pc game,pc games|παιχνίδια pc
camera|AV||camera,cameras,digital camera,mirrorless camera,dslr|φωτογραφική μηχανή,φωτογραφικές μηχανές,κάμερα,κάμερες
action_camera|AV|camera|action camera,action cameras,action cam|κάμερα δράσης
microphone|AV||microphone,microphones,mic|μικρόφωνο,μικρόφωνα
projector|AV||projector,projectors|προτζέκτορας,βιντεοπροβολέας
projector_screen|AV||projector screen,projector screens,projection screen,projection screens|οθόνη προβολής,οθόνες προβολής
amplifier|AV||amplifier,amplifiers,av receiver|ενισχυτής,ενισχυτές,ραδιοενισχυτής
engine_oil|CP||engine oil,motor oil,car oil|λάδι αυτοκινήτου,λάδια αυτοκινήτου,λάδι κινητήρα,λάδια κινητήρα
oil_filter|CP||oil filter,oil filters|φίλτρο λαδιού,φίλτρα λαδιού
air_filter|CP||engine air filter,air filter,air filters|φίλτρο αέρα,φίλτρα αέρα
cabin_filter|CP||cabin filter,cabin filters,pollen filter|φίλτρο καμπίνας,φίλτρα καμπίνας
car_battery|CP||car battery,car batteries,vehicle battery|μπαταρία αυτοκινήτου,μπαταρίες αυτοκινήτου
jump_starter|CP||jump starter,jump starters,car jump starter,car jump starters,jump starter power bank,jump starter power banks,battery booster pack,battery booster packs|εκκινητής μπαταρίας
brake_pads|CP||brake pads,brake pad,brake discs,brake disc|τακάκια,τακάκια φρένων,δισκόπλακες,δισκόπλακα
wiper_blades|CP||wiper blades,wiper blade,wipers|υαλοκαθαριστήρες,υαλοκαθαριστήρας,μάκτρα
coolant|CP||coolant,antifreeze|αντιψυκτικό,ψυκτικό υγρό
spark_plugs|CP||spark plug,spark plugs|μπουζί
tyres|TY||tyre,tyres,tire,tires,car tyre,car tyres,car tire,car tires,winter tyre,winter tyres,winter tire,winter tires,snow tyre,snow tyres,summer tyre,summer tyres,summer tire,summer tires,all season tyre,all season tyres,all season tire,all season tires,all seasons tyres,all weather tyre,all weather tyres,4 season tyre,4 season tyres,4 seasons tyres,four season tyre,four season tyres,run flat tyre,run flat tyres,runflat tyre,runflat tyres,run flats,van tyre,van tyres|λάστιχα,λάστιχο,λάστιχα αυτοκινήτου,ελαστικά,ελαστικό,ελαστικά αυτοκινήτου,χειμερινά λάστιχα,λάστιχα χειμερινά,χειμερινά ελαστικά,ελαστικά χειμερινά,καλοκαιρινά λάστιχα,λάστιχα καλοκαιρινά,θερινά ελαστικά
motorcycle_tyres|TY||motorcycle tyres,motorcycle tyre,motorcycle tires,motorcycle tire,motorbike tyres,motorbike tyre,motorbike tires,motorbike tire,scooter tyres,scooter tyre,scooter tires,scooter tire,moped tyres,moped tyre|λάστιχα μηχανής,λάστιχο μηχανής,ελαστικά μηχανής,ελαστικά μοτοσυκλέτας
quad_tyres|TY||quad tyres,quad tyre,quad bike tyres,quad bike tyre,atv tyres,atv tyre,atv tires,atv tire,utv tyres,utv tyre|λάστιχα γουρούνας,ελαστικά γουρούνας
alloy_wheels|TY||alloy wheels,alloy wheel,rims|ζάντες,ζάντα,ζάντες αλουμινίου
dash_cam|TY||dash cam,dash cams,dashcam,car camera|κάμερα αυτοκινήτου,κάμερες αυτοκινήτου
child_car_seat|TY||child car seat,child car seats,car seat,baby car seat,booster seat|παιδικό κάθισμα,παιδικά καθίσματα,κάθισμα αυτοκινήτου,παιδικό κάθισμα αυτοκινήτου
ratchet_strap|TY||ratchet strap,ratchet straps,tie down strap,tie down straps,cargo strap,cargo straps|ιμάντας πρόσδεσης,ιμάντες πρόσδεσης
snow_chains|TY||snow chains,tyre chains|αλυσίδες χιονιού,αλυσίδες
bicycle|MO||bicycle,bicycles,bike,bikes,city bike,mountain bike,mountain bikes|ποδήλατο,ποδήλατα,ποδήλατο πόλης,ποδήλατο βουνού
e_bike|MO|bicycle|electric bike,electric bikes,electric bicycle,e bike,ebike|ηλεκτρικό ποδήλατο,ηλεκτρικά ποδήλατα
helmet|MO||helmet,helmets|κράνος,κράνη
bicycle_helmet|MO|helmet|bicycle helmet,bicycle helmets,bike helmet,bike helmets,cycling helmet|κράνος ποδηλάτου,κράνη ποδηλάτου
bike_light|MO||bike light,bike lights,bicycle light,bicycle lights,cycle light,cycle lights,cycling light,cycling lights|φως ποδηλάτου,φώτα ποδηλάτου
moto_helmet|MO|helmet|motorcycle helmet,motorcycle helmets,motorbike helmet,moto helmet|κράνος μηχανής,κράνη μηχανής,κράνος μοτοσυκλέτας
intercom|MO||motorcycle intercom,motorcycle intercoms,motorbike intercom,motorbike intercoms,helmet intercom,helmet intercoms,~intercom,~intercoms|ενδοεπικοινωνία μοτοσυκλέτας
scooter|MO||scooter,scooters,kick scooter|πατίνι,πατίνια
e_scooter|MO|scooter|electric scooter,electric scooters,e scooter|ηλεκτρικό πατίνι,ηλεκτρικά πατίνια
bike_lock|MO||bike lock,bike locks,bicycle lock|κλειδαριά ποδηλάτου,λουκέτο ποδηλάτου
drill|PT||drill,drills,power drill,power drills,drill driver,combi drill,impact drill,hammer drill,~drill and impact driver,~drill and impact driver set,~drill and impact driver kit,~combi drill and impact driver,~combi drill and impact driver set,~combi drill and impact driver kit,~drill impact driver,~drill impact driver set,~drill driver and impact driver,~drill driver set,~drill driver sets|δράπανο,δράπανα,δραπανοκατσάβιδο,κρουστικό δράπανο
rotary_hammer|PT||rotary hammer,rotary hammers,sds drill,demolition hammer|πιστολέτο,πιστολέτα,κατεδαφιστικό
impact_driver|PT||impact driver,impact drivers|παλμικό κατσαβίδι
angle_grinder|PT||angle grinder,angle grinders,grinder|τροχός,τροχοί,γωνιακός τροχός
bench_grinder|PT||bench grinder,bench grinders|δίδυμος τροχός,δίδυμοι τροχοί
die_grinder|PT||die grinder,die grinders,air die grinder,air die grinders|ευθύς λειαντήρας,ευθείς λειαντήρες
impact_wrench|PT||impact wrench,impact wrenches,air impact wrench,air impact wrenches,cordless impact wrench,cordless impact wrenches,impact gun,impact guns,nut runner,nut runners,~rattle gun,~wheel gun,~wheel guns|μπουλονόκλειδο
reciprocating_saw|PT||reciprocating saw,reciprocating saws,recip saw,recip saws,sabre saw,sabre saws,scorpion saw,scorpion saws|σπαθοσέγα,σπαθοσέγες
table_saw|PT||table saw,table saws,site saw,site saws,bench saw,bench saws|πριόνι πάγκου
bandsaw|PT||bandsaw,bandsaws,band saw,band saws|πριονοκορδέλα,πριονοκορδέλες
lathe|PT||lathe,lathes,wood lathe,wood lathes,metal lathe,metal lathes,mini lathe,mini lathes|τόρνος
polisher|PT||~polisher,~polishers,car polisher,car polishers,polishing machine,polishing machines,sander polisher,sander polishers|αλοιφαδόρος
shot_blaster|PT||shot blaster,shot blasters,sand blaster,sand blasters,sandblaster,sandblasters,shot blasting kit,shot blasting kits,blast cabinet,blast cabinets|αμμοβολή
scroll_saw|PT||scroll saw,scroll saws|ξεγυριστήρι
cut_off_saw|PT||chop saw,chop saws,cut off saw,cut off saws,disc cutter,disc cutters|δισκοπρίονο μετάλλου
tile_cutter|PT||tile cutter,tile cutters,tile saw,tile saws|κόφτης πλακιδίων
wood_router|PT||wood router,wood routers,plunge router,plunge routers,woodworking router,woodworking routers,trim router,trim routers,trimming router,trimming routers,palm router,palm routers,router trimmer,router trimmers,laminate trimmer,laminate trimmers|ρούτερ ξύλου
planer|PT||~planer,~planers,electric planer,electric planers,wood planer,wood planers,power planer,power planers,thickness planer,thickness planers,planer thicknesser,planer thicknessers,thicknesser,thicknessers|πλάνη,πλάνες
paddle_mixer|PT||paddle mixer,paddle mixers,paddle mixer drill,paddle mixer drills,cement mixer,cement mixers,concrete mixer,concrete mixers,plaster mixer,plaster mixers,mortar mixer,mortar mixers|αναδευτήρας,μπετονιέρα
paint_sprayer|PT||paint sprayer,paint sprayers,paint spray gun,paint spray guns,spray gun,spray guns,airless sprayer,airless sprayers,airless paint sprayer,airless paint sprayers,paint spray system,paint spray systems|πιστόλι βαφής
circular_saw|PT||circular saw,circular saws,~plunge saw,~plunge saws,~track saw,~track saws,~skill saw,~skilsaw|δισκοπρίονο,δισκοπρίονα
jigsaw|PT||jigsaw,jigsaws|σέγα,σέγες
mitre_saw|PT||mitre saw,miter saw,mitre saws|φαλτσοπρίονο
sander|PT||sander,sanders,orbital sander,belt sander|τριβείο,τριβεία
heat_gun|PT||heat gun,heat guns|πιστόλι θερμού αέρα
air_compressor|PT||air compressor,air compressors,compressor|αεροσυμπιεστής,αεροσυμπιεστές,κομπρεσέρ
multi_tool|PT||oscillating multi tool,multi tool,multitool|πολυεργαλείο
rotary_tool|PT|multi_tool|rotary tool,rotary tools,rotary multi tool,rotary multi tools,rotary multitool,rotary multitools|περιστροφικό πολυεργαλείο
nail_gun|PT||nail gun,nailer,nail guns,nailers|καρφωτικό,καρφωτικά
staple_gun|PT||staple gun,staple guns,hand tacker,hand tackers,multi tacker,multi tackers|συρραπτικό χειρός,πιστόλι συρραφής
welder|PT||welder,welding machine|ηλεκτροκόλληση,ηλεκτροκολλήσεις
screwdriver|HT||screwdriver,screwdrivers|κατσαβίδι
screwdriver_set|HT|screwdriver|screwdriver set,screwdriver sets|σετ κατσαβίδια,σετ κατσαβιδιών,κατσαβίδια
socket_set|HT||socket set,socket sets,ratchet set,~spark plug socket,~spark plug sockets|καρυδάκια,σετ καρυδάκια,κασετίνα καρυδάκια
spanner|HT||spanner,spanners,wrench,wrenches|γερμανοπολύγωνο,γερμανοπολύγωνα,γαλλικό κλειδί
torque_wrench|HT|spanner|torque wrench,torque wrenches,torque spanner,torque spanners,wheel nut torque wrench,wheel torque wrench,lug nut torque wrench|δυναμόκλειδο,δυναμόκλειδα
pipe_wrench|HT|spanner|pipe wrench,pipe wrenches,stillson wrench,stillson wrenches,stillson pipe wrench,stillson pipe wrenches,~stillson,~stillsons,stilson wrench,stilson pipe wrench|σωληνοκάβουρας,σωληνοκάβουρες
strap_wrench|HT|spanner|strap wrench,strap wrenches,chain wrench,chain wrenches|ιμαντόκλειδο,αλυσόκλειδο
oil_filter_wrench|HT|spanner|oil filter wrench,oil filter wrenches,filter wrench,filter wrenches,oil filter swivel wrench|φιλτρόκλειδο,φιλτρόκλειδα
basin_wrench|HT|spanner|basin wrench,basin wrenches|κλειδί νιπτήρα,κλειδιά νιπτήρα
tap_wrench|HT|spanner|tap wrench,tap wrenches|μανέλα κολαούζου
wheel_wrench|HT|spanner|wheel wrench,wheel wrenches,lug wrench,lug wrenches,wheel brace,wheel braces,wheel nut wrench,wheel nut wrenches,wheel nut lug wrench|σταυρόκλειδο,σταυρόκλειδα
pliers|HT||pliers,~plier,~mole grips,~mole grip,~mole wrench,~vise grips,~vise grip,~locking plier,crimping tool,crimping tools,crimping pliers,~crimper,~crimpers|πένσα,πένσες,μυτοτσίμπιδο
hammer|HT||hammer,hammers,mallet,mallets,rubber mallet,rubber mallets,sledge hammer,sledge hammers,sledgehammer,sledgehammers,claw hammer,claw hammers,club hammer,club hammers|σφυρί,σφυριά
ratchet|HT||~ratchet,~ratchets,ratchet handle,ratchet handles,socket ratchet,socket ratchets|καστάνια,καστάνιες
cordless_ratchet|PT|ratchet,spanner|cordless ratchet,cordless ratchets,cordless ratchet wrench,cordless ratchet wrenches,air ratchet,air ratchets,air ratchet wrench,air ratchet wrenches,power ratchet,power ratchets,electric ratchet,electric ratchets,electric ratchet wrench,electric ratchet wrenches,battery ratchet,battery ratchets|καστάνια μπαταρίας,καστάνιες μπαταρίας,καστάνια αέρος,καστάνιες αέρος
breaker_bar|HT||breaker bar,breaker bars|μανέλα καρυδάκια
pry_bar|HT||pry bar,pry bars,pry bar set,pry bar sets,crowbar,crowbars,crow bar,crow bars,wrecking bar,wrecking bars|λοστός,λοστοί
tap_and_die|HT||tap and die set,tap and die sets,tap die set,tap die sets,tap and die,taps and dies,thread tap,thread taps,thread tap set,thread tap sets,threading die,threading dies,die nut,die nuts,split die,split dies,tap and split die set|κολαούζα,κολαούζο,φιλιέρες
grease_gun|HT||grease gun,grease guns,grease pump,grease pumps|γρασαδόρος,γρασαδόροι
pipe_cutter|HT||pipe cutter,pipe cutters,tube cutter,tube cutters,tubing cutter,tubing cutters|σωληνοκόφτης,σωληνοκόφτες
bolt_cutters|HT||bolt cutters,bolt cutter,bolt cropper,bolt croppers|μπετοψάλιδο,κόφτης μπουλονιών
wire_cutters|HT||wire cutters,wire cutter,side cutters,side cutter,cable cutters,cable cutter,diagonal cutters,diagonal cutter,cable cropper,cable croppers,cable shears,cutting nippers,cutting nipper|πλαγιοκόφτης,κόφτης καλωδίων
wire_strippers|HT||wire strippers,wire stripper,cable strippers,cable stripper,wire stripping pliers|απογυμνωτής καλωδίων
tin_snips|HT||tin snips,aviation snips,metal snips,~snips|ψαλίδι λαμαρίνας
glass_cutter|HT||glass cutter,glass cutters|κόφτης γυαλιού
calipers|HT||vernier caliper,vernier calipers,digital caliper,digital calipers,outside caliper,outside calipers,inside caliper,inside calipers,~caliper,~calipers|παχύμετρο
chisel|HT||chisel,chisels,wood chisel,wood chisels,cold chisel,cold chisels,bolster chisel,bolster chisels,brick bolster,brick bolsters,chisel set,chisel sets|σκαρπέλο,σκαρπέλα
reamer|HT||reamer,reamers,hand reamer,hand reamers|γλύφανο
chalk_line|HT||chalk line,chalk lines,brick line,brick lines,string line,string lines,builders line,builders lines|ράμμα
measuring_wheel|HT||measuring wheel,measuring wheels|οδόμετρο
plunger|HT||plunger,plungers,sink plunger,sink plungers,toilet plunger,toilet plungers|βεντούζα αποχέτευσης
plastering_float|HT||plasterers float,plasterers floats,plastering float,plastering floats,render float,render floats,wood float,wood floats,sponge float,sponge floats,plasterers hawk,plasterers hawks,plastering hawk,plastering hawks|φραγκόφτυαρο
circuit_tester|HT||circuit tester,circuit testers,voltage tester,voltage testers,mains tester,mains testers,socket tester,socket testers|δοκιμαστικό ρεύματος
inspection_mirror|HT||inspection mirror,inspection mirrors|καθρέφτης επιθεώρησης
riveter|HT||riveter,riveters,rivet gun,rivet guns,pop rivet gun,pop rivet guns,riveter gun,riveter guns,riveting tool,riveting tools,rivet nut tool,rivet nut tools|πριτσιναδόρος,πριτσιναδόροι
pin_punch|HT||pin punch,pin punches,pin punch set,pin punch sets,~punch set,~punch sets,centre punch,centre punches,center punch,hollow punch set,number punch set,letter punch set|ζουμπάς,ζουμπάδες
gear_puller|HT||gear puller,gear pullers,bearing puller,bearing pullers,hub puller,hub pullers,puller set,puller sets,hydraulic puller,hydraulic pullers|εξωλκέας,εξωλκείς
hand_file|HT||hand file,hand files,metal file,metal files,needle file,needle files,wood rasp,wood rasps,~file set,~file sets|λίμα,λίμες
hand_plane|HT||hand plane,hand planes,block plane,block planes,bench plane,bench planes,smoothing plane,smoothing planes,rebate plane,jointer plane,jack plane|πλάνη χειρός
clamp|HT||~clamp,~clamps,g clamp,g clamps,screw clamp,screw clamps,bar clamp,bar clamps,sash clamp,sash clamps,spring clamp,spring clamps,quick clamp,quick clamps,trigger clamp,trigger clamps,toggle clamp,toggle clamps,f clamp,f clamps|σφιγκτήρας,σφιγκτήρες
bench_vice|HT||bench vice,bench vices,engineers vice,engineers vices,woodworking vice,woodworking vices,drill press vice,drill press vices,~vice|μέγγενη,μέγγενες
trowel|HT||trowel,trowels|μυστρί,μυστριά
sanding_block|HT||sanding block,sanding blocks,hand sanding block,hand sanding blocks,hand sander,hand sanders,hand sanding pad,hand sanding pads|τάκος τριψίματος
sharpener|HT||~sharpener,~sharpeners,knife sharpener,knife sharpeners,blade sharpener,blade sharpeners,tool sharpener,tool sharpeners,sharpening stone,sharpening stones,sharpening steel,sharpening steels,whetstone,whetstones|ακονιστήρι,ακονιστήρια
caulking_gun|HT||caulking gun,caulking guns,caulk gun,caulk guns,sealant gun,sealant guns,mastic gun,mastic guns,silicone gun,silicone guns|πιστόλι σιλικόνης
foam_gun|HT||foam gun,foam guns,expanding foam gun,expanding foam guns|πιστόλι αφρού
allen_keys|HT||allen keys,allen key,allen key set,allen key sets,hex keys,hex key,hex key set,hex key sets,hexagon key,hexagon keys,torx key,torx keys,hexagon allen key,hexagon allen keys|κλειδιά άλεν,κλειδί άλεν
paint_brush|HT||paint brush,paint brushes,paintbrush,paintbrushes,paint brush set,paint brush sets,decorating brush,decorating brushes|πινέλο,πινέλα
paint_roller|HT||paint roller,paint rollers,paint roller set,paint roller sets|ρολό βαψίματος,ρολά βαψίματος
torch|HT||~torch,~torches,led torch,led torches,hand torch,hand torches,flashlight,flashlights,pocket torch,pocket torches,rechargeable torch,rechargeable torches,pen torch,pen torches,inspection torch,inspection torches|φακός,φακοί
head_torch|HT|torch|head torch,head torches,headtorch,headtorches,headband torch,~headlamp,~headlamps,~head lamp,~head lamps|φακός κεφαλής,φακοί κεφαλής
blow_torch|HT||blow torch,blow torches,blowtorch,blowtorches,blow lamp,blow lamps,plumbers torch,plumbers torches,plumbers blow torch,gas torch,gas torches|φλόγιστρο
work_light|HT||work light,work lights,worklight,worklights,inspection light,inspection lights,inspection lamp,inspection lamps,site light,site lights,work lamp,work lamps|φως εργασίας,προβολέας εργασίας
sack_truck|HT||sack truck,sack trucks,hand truck,hand trucks,sack barrow,sack barrows,platform trolley,platform trolleys|καρότσι μεταφοράς
tape_measure|HT||tape measure,measuring tape,tape measures,measuring tapes|μετροταινία
laser_measure|HT||laser measure,laser measures,laser distance measure,laser distance measures,laser distance meter,laser distance meters,laser measuring tool,laser measuring tools,laser tape measure|μετρητής λέιζερ
steel_rule|HT||steel rule,steel rules,steel ruler,steel rulers,metal ruler,metal rulers,folding rule,folding rules,~ruler,~rulers,straight edge,straight edges|χάρακας,μεταλλικός χάρακας
try_square|HT||try square,try squares,combination square,combination squares,set square,set squares,carpenters square,speed square,framing square,roofing square|γωνιά ξυλουργού
stud_finder|HT||stud finder,stud finders,stud detector,stud detectors,stud sensor,stud sensors,wall scanner,wall scanners,cable detector,cable detectors,pipe detector,pipe detectors,cable sensor,cable sensors|ανιχνευτής τοίχου
thermal_camera|HT||thermal imaging camera,thermal imaging cameras,thermal camera,thermal cameras,thermal imager,thermal imagers|θερμική κάμερα,θερμοκάμερα
inspection_camera|HT||inspection camera,inspection cameras,borescope,borescopes,endoscope,endoscopes|κάμερα επιθεώρησης
spirit_level|HT||spirit level,spirit levels|αλφάδι,αλφάδια
laser_level|HT||laser level,laser levels,cross line laser,cross line lasers,line laser level,line laser levels,rotary laser level,rotary laser levels,rotation laser level,rotation laser levels,laser spirit level,laser spirit levels|αλφάδι λέιζερ,αλφάδια λέιζερ
utility_knife|HT||utility knife,cutter knife,stanley knife,retractable knife,retractable blade knife,trimming knife,snap off knife,snap off blade knife,box cutter,carpet knife|κοπίδι,κοπίδια
drill_bits|HT||drill bits,drill bit set|τρυπάνια,τρυπάνι,μύτες δραπάνου
tool_box|HT||tool box,toolbox,tool case,tool boxes,toolboxes,tool cases|εργαλειοθήκη,εργαλειοθήκες
tool_chest|HT||tool chest,tool chests,tool cabinet,tool cabinets,roller cabinet,roller cabinets,roll cab,roll cabs,tool trolley,tool trolleys|εργαλειοφόρος
tool_bag|HT||tool bag,tool bags,tool backpack,tool backpacks,tool holdall,tool holdalls,tool belt,tool belts|τσάντα εργαλείων
multimeter|HT||multimeter,multimeters,clamp meter,clamp meters|πολύμετρο
soldering_iron|HT||soldering iron,soldering station,soldering stations,soldering torch,soldering torches|κολλητήρι
hand_saw|HT||hand saw,hand saws,pruning saw,pruning saws,hand tile saw,hand tile saws,~hacksaw,~hacksaws,~hack saw,~hack saws|πριόνι,πριόνια,πριόνι κλαδέματος
work_gloves|HT|gloves|work gloves|γάντια εργασίας
lawn_mower|GA||lawn mower,lawn mowers,lawnmower,mower|χλοοκοπτικό,χλοοκοπτικά,μηχανή γκαζόν
robot_mower|GA|lawn_mower|robotic lawn mower,robot mower,robot lawn mower|ρομποτικό χλοοκοπτικό
brush_cutter|GA||brush cutter,brush cutters,strimmer,grass trimmer,line trimmer|θαμνοκοπτικό,θαμνοκοπτικά,χορτοκοπτικό
hedge_trimmer|GA||hedge trimmer,hedge trimmers,hedge cutter,hedge cutters|μπορντουροψάλιδο
chainsaw|GA||chainsaw,chainsaws,chain saw|αλυσοπρίονο,αλυσοπρίονα
leaf_blower|GA||leaf blower,leaf blowers|φυσητήρας,φυσητήρες
pressure_washer|GA||pressure washer,pressure washers,jet washer,jet washers,~jet wash,power washer,power washers|πλυστικό,πλυστικό μηχάνημα,πλυστικά
garden_hose|GA||garden hose,garden hoses,hose,hose pipe,hose pipes,hosepipe,hosepipes|λάστιχο ποτίσματος,λάστιχο κήπου
water_pump|GA||water pump,garden pump,submersible pump|αντλία νερού,αντλία,αντλίες
tiller|GA||tiller,tillers,cultivator|σκαπτικό,φρέζα,καλλιεργητής
ladder|GA||ladder,ladders,step ladder,telescopic ladder|σκάλα,σκάλες,τηλεσκοπική σκάλα
step_stool|GA||step stool,step stools,kick stool,kick stools,kick step stool|σκαλάκι
work_platform|GA||work platform,work platforms,working platform,working platforms,hop up platform,step platform,step platforms|πλατφόρμα εργασίας
scaffold_tower|GA||scaffold tower,scaffold towers,scaffolding tower,scaffolding towers|σκαλωσιά
post_hole_digger|GA||post hole digger,post hole diggers,posthole digger,posthole diggers,earth auger,earth augers|τρυπάνι εδάφους
garden_shed|GA||garden shed,garden sheds,shed,sheds,metal shed,metal sheds,storage shed,storage sheds,bike shed,bike sheds,tool shed,tool sheds|αποθήκη κήπου,αποθήκες κήπου
awning|GA||awning,awnings,patio awning,patio awnings|τέντα,τέντες
garden_sprayer|GA||garden sprayer,sprayer,plant spray bottle,plant spray bottles,plant mister,plant misters|ψεκαστήρας,ψεκαστήρες
paint|GA||paint,wall paint,primer|χρώμα τοίχου,μπογιά,αστάρι
tap|GA||tap,taps,faucet,mixer tap|βρύση,βρύσες,μπαταρία νιπτήρα,μπαταρία κουζίνας
blood_pressure_monitor|HE||blood pressure monitor,blood pressure monitors,bp monitor|πιεσόμετρο,πιεσόμετρα,μετρητής πίεσης
heart_rate_monitor|HE||~heart rate monitor,~heart rate monitors,heart rate strap,heart rate straps,heart rate chest strap,heart rate chest straps|μετρητής παλμών,παλμογράφος
thermometer|HE||thermometer,thermometers|θερμόμετρο,θερμόμετρα
pulse_oximeter|HE||pulse oximeter,oximeter|οξύμετρο,παλμικό οξύμετρο
smoke_detector|HE||smoke detector,smoke alarm,carbon monoxide detector|ανιχνευτής καπνού,ανιχνευτής μονοξειδίου
safe|HE||~safe,~safes,home safe,home safes,security safe,security safes,office safe,office safes,underfloor safe,underfloor safes,floor safe,floor safes,wall safe,wall safes,deposit safe,deposit safes,hotel safe,hotel safes,laptop safe,laptop safes,~safe box,~safe boxes,gun safe,gun safes,gun cabinet,gun cabinets,charging safe,charging safes,battery safe,battery safes,vehicle safe,vehicle safes|χρηματοκιβώτιο,χρηματοκιβώτια
key_safe|HE||key safe,key safes,key box,key boxes,key cabinet,key cabinets,key lock box,key lock boxes,key storage box,key storage boxes,key access|κλειδοθήκη ασφαλείας,κλειδοθήκες ασφαλείας
padlock|HE||padlock,padlocks,combination padlock,combination padlocks|λουκέτο,λουκέτα
smart_lock|HE||smart lock,smart locks,smart door lock,smart door locks,keyless door lock,keyless door locks|έξυπνη κλειδαριά
door_lock|HE||door lock,door locks,mortice lock,mortice locks,rim lock,rim locks,euro cylinder,euro cylinders,cylinder lock,cylinder locks,night latch,night latches,nightlatch,nightlatches|κλειδαριά,κλειδαριές
door_handle|HT||door handle,door handles,door knob,door knobs|πόμολο,πόμολα
burglar_alarm|HE||burglar alarm,burglar alarms,house alarm,house alarms,home alarm,home alarms,alarm system,alarm systems,home security system,home security systems,shed alarm|συναγερμός,συναγερμοί
bathroom_scale|HE||bathroom scale,bathroom scales,body scale|ζυγαριά μπάνιου,ζυγαριά
massager|HE||massager,massage gun|συσκευή μασάζ
joint_support|HE||knee support,knee supports,knee brace,knee braces,knee sleeve,knee sleeves,elbow support,elbow supports,elbow brace,elbow braces,elbow sleeve,elbow sleeves,ankle support,ankle supports,ankle brace,ankle braces,wrist support,wrist supports,wrist brace,wrist braces,back brace,back braces|επιγονατίδα,επιγονατίδες
vitamins|HE||vitamins,~vitamin,multivitamin,multivitamins,~supplement,~supplements,food supplement,food supplements,supplement tablets,supplement tablet,vitamin tablets,vitamin tablet|βιταμίνες,συμπλήρωμα διατροφής
protein_powder|HE||protein powder,protein powders,whey protein,protein shake,protein shakes|πρωτεΐνη σε σκόνη
motion_sensor|HE||~motion sensor,~motion sensors,~motion detector,~motion detectors,~pir sensor,~pir sensors|ανιχνευτής κίνησης
glucose_meter|HE||glucose meter,blood glucose meter|μετρητής σακχάρου,σακχαρόμετρο
electric_shaver|BE||electric shaver,electric shavers,shaver,shavers,razor|ξυριστική μηχανή,ξυριστικές μηχανές,ξυριστική
hair_clipper|BE||hair clipper,hair clippers,beard trimmer,trimmer|κουρευτική μηχανή,κουρευτική
hair_dryer|BE||hair dryer,hair dryers,hairdryer|πιστολάκι,πιστολάκι μαλλιών,σεσουάρ
hair_straightener|BE||hair straightener,hair straighteners,flat iron,~straighteners,~straightener,hair straightening iron,hair straightening irons,straightening iron,straightening irons|ισιωτική,ισιωτική μαλλιών,πρέσα μαλλιών
electric_toothbrush|BE||electric toothbrush,electric toothbrushes|ηλεκτρική οδοντόβουρτσα
epilator|BE||epilator,epilators|αποτριχωτική μηχανή
shampoo|BE||shampoo,shampoos|σαμπουάν
conditioner|BE||~conditioner,~conditioners,hair conditioner,hair conditioners|μαλακτικό μαλλιών
body_wash|BE||body wash,body washes,bodywash,shower gel,shower gels|αφρόλουτρο,αφρόλουτρα
soap|BE||~soap,~soaps,soap bar,soap bars,hand soap,hand soaps,bath bar,bath bars|σαπούνι,σαπούνια
body_lotion|BE||body lotion,body lotions,body cream,body creams,body butter,body butters,hand cream,hand creams|κρέμα σώματος,κρέμα χεριών
face_wash|BE||face wash,face washes,facial cleanser,facial cleansers,face cleanser,face cleansers,~cleanser,~cleansers|καθαριστικό προσώπου
serum|BE||~serum,~serums,face serum,face serums,hair serum,hair serums,facial serum,facial serums|ορός προσώπου
body_mist|BE||body mist,body mists,body spray,body sprays,fragrance mist,fragrance mists,hair mist,hair mists,perfume mist,perfume mists|σπρέι σώματος
face_cream|BE||face cream,moisturiser,moisturizer,moisturisers,moisturizers,face creams,face moisturiser,face moisturisers,facial moisturiser,day cream,day creams,night cream,night creams|κρέμα προσώπου,ενυδατική κρέμα
perfume|BE||perfume,perfumes,fragrance,parfum,perfume spray,parfum spray,cologne,colognes,eau de cologne,cologne spray,~aftershave,~aftershaves,~after shave,~after shaves|άρωμα,αρώματα,κολόνια,κολόνιες
eau_de_toilette|BE|perfume|eau de toilette,eau de toilette spray|eau de toilette
eau_de_parfum|BE|perfume|eau de parfum,eau de parfum spray|eau de parfum
sunscreen|BE||sunscreen,sun cream|αντηλιακό,αντηλιακά
baby_stroller|BK||stroller,strollers,baby stroller,baby strollers,pushchair,pram,buggy|καρότσι μωρού,καροτσάκι μωρού,καρότσι,καροτσάκι
baby_carrier|BK||baby carrier,baby carriers|μάρσιπος
high_chair|BK||high chair,high chairs|καρεκλάκι φαγητού
baby_monitor|BK||baby monitor,baby monitors|ενδοεπικοινωνία μωρού
cot|BK||cot,cots,crib,travel cot,cot bed,cot beds,cotbed,cotbeds|κούνια μωρού,κούνια,παρκοκρέβατο
nappies|BK||nappies,diapers|πάνες,πάνες μωρού
baby_clothes|CL||~baby clothes,~baby clothing,~baby wear,~babywear,~baby grow,~baby grows,~babygrow,~babygrows,~baby bodysuit,~baby bodysuits,~baby vest,~baby vests,~baby sleepsuit,~baby sleepsuits,~sleepsuit,~sleepsuits,~newborn clothes,~baby outfit,~baby outfits,~baby dress,~baby dresses|βρεφικά ρούχα,μωρουδιακά
toy|BK||toy,toys|παιχνίδι,παιχνίδια
tabletop_miniature|BK||tabletop miniature,tabletop miniatures,dungeons and dragons miniature,dungeons and dragons miniatures,rpg miniature,rpg miniatures,wargaming miniature,wargaming miniatures,fantasy miniature,fantasy miniatures,~miniature,~miniatures|μινιατούρα επιτραπέζιου,μινιατούρες επιτραπέζιων
soft_toy|BK|toy|soft toy,soft toys,baby comforter,baby comforters,plush toy,plush toys,plushie,plushies,teddy bear,teddy bears,~teddy,~teddies,cuddly toy,cuddly toys,stuffed toy,stuffed toys,stuffed animal,stuffed animals|λούτρινο,λούτρινα,λούτρινο παιχνίδι,λούτρινα παιχνίδια
pet_toy|BK||dog toy,dog toys,cat toy,cat toys,pet toy,pet toys,puppy toy,puppy toys,kitten toy,kitten toys|παιχνίδι σκύλου,παιχνίδια σκύλου,παιχνίδι γάτας,παιχνίδια γάτας
punching_bag|BK||punching bag,punching bags,punch bag,punch bags,punchbag,punchbags,boxing bag,boxing bags|σάκος πυγμαχίας,σάκοι πυγμαχίας
dog_food|BK||dog food|τροφή σκύλου,τροφή για σκύλους
cat_food|BK||cat food|τροφή γάτας,τροφή για γάτες
treadmill|BK||treadmill,treadmills,running machine,running machines|διάδρομος γυμναστικής,διάδρομος
exercise_bike|BK||exercise bike,exercise bikes,spin bike,spin bikes,spinning bike,spinning bikes,stationary bike,stationary bikes,static bike,static bikes|στατικό ποδήλατο
elliptical_trainer|BK||cross trainer,cross trainers,elliptical trainer,elliptical trainers,elliptical cross trainer,elliptical cross trainers,~elliptical,~ellipticals|ελλειπτικό μηχάνημα,ελλειπτικό γυμναστικής,ελλειπτικά μηχανήματα
dumbbells|BK||dumbbells,dumbbell,hand weight,hand weights|αλτήρες,βαράκια
barbell|BK||barbell,barbells,barbell set,barbell sets,barbell bar,curl bar|μπάρα,μπάρες
weight_plates|BK||weight plate,weight plates,olympic plate,olympic plates,bumper plate,bumper plates|δίσκοι βαρών,δίσκος βαρών
yoga_mat|BK||yoga mat,exercise mat,yoga mats,exercise mats,fitness mat,fitness mats,gym mat,gym mats,pilates mat,pilates mats|στρώμα γιόγκα,στρωματάκι γυμναστικής
tent|BK||tent,tents|σκηνή,σκηνές
play_tent|BK|toy|play tent,play tents,kids tent,kids tents,kids play tent,kids play tents,play teepee,play teepees,kids teepee,kids teepees|σκηνή παιχνιδιού,σκηνές παιχνιδιού,παιδική σκηνή,παιδικές σκηνές
sleeping_bag|BK||sleeping bag,sleeping bags|υπνόσακος,υπνόσακοι
trousers|CL||trousers,pants,pant,chinos,cargo trousers,~trouser|παντελόνι,παντελόνια
ski_trousers|CL|trousers|ski trousers,ski trouser,ski pants,ski pant,salopettes,ski salopettes,ski suit,ski suits,snowboard pants,snowboard trousers|παντελόνι σκι,παντελόνια σκι
joggers|CL|trousers|joggers,jogger,jogging bottoms,track pants,track pant,tracksuit bottoms,sweatpants,trackie bottoms,trackies,track bottoms,tracky bottoms|παντελόνι φόρμας,παντελόνια φόρμας
work_trousers|CL|trousers|work trousers,work pants|παντελόνι εργασίας,παντελόνια εργασίας
jeans|CL||jeans|τζιν
jacket|CL||jacket,jackets,coat,coats,~parka,~parkas,~anorak,~anoraks,~windbreaker,~windbreakers,~windcheater,~windcheaters,overcoat,overcoats|μπουφάν,παλτό,μπουφάν χειμερινό
ski_jacket|CL|jacket|ski jacket,ski jackets,ski coat,ski coats,snowboard jacket,snowboard jackets,snowboarding jacket,snowboarding jackets|μπουφάν σκι
blazer|CL|jacket|blazer,blazers,~suit jacket,~suit jackets,~tuxedo jacket,~tuxedo jackets,~dinner jacket,~dinner jackets|σακάκι,σακάκια
fleece|CL|jacket|fleece jacket,fleece jackets,fleece top,fleece tops,~fleece,~fleeces|φλις
track_top|CL||track top,track tops,track jacket,track jackets,tracksuit top,tracksuit tops|ζακέτα φόρμας,ζακέτες φόρμας
gilet|CL||gilet,gilets,body warmer,body warmers,bodywarmer,bodywarmers|γιλέκο,γιλέκα
waistcoat|CL||waistcoat,waistcoats|γιλέκο κοστουμιού,γιλέκα κοστουμιού
t_shirt|CL||t shirt,t shirts,tshirt,tee,tees,tee shirt,tee shirts|μπλουζάκι,μπλουζάκια,κοντομάνικο,μπλούζα
tank_top|CL|top|tank top,tank tops,vest top,vest tops|αμάνικο μπλουζάκι,αμάνικα μπλουζάκια
top|CL||womens top,womens tops,ladies top,ladies tops,~tops,~long sleeve top,~long sleeve tops,~sleeveless top,~sleeveless tops,~gym top,~gym tops,~going out top,~going out tops,~thermal top,~thermal tops,~summer top,~summer tops,~knitted top,~knitted tops|γυναικεία μπλούζα,γυναικείες μπλούζες
blouse|CL|top|blouse,blouses|πουκαμίσα
crop_top|CL|top|crop top,crop tops,cropped top,cropped tops|κροπ τοπ
bra|CL||bra,bras,bralette,bralettes|σουτιέν
sports_bra|CL|bra|sports bra,sports bras,bra top,bra tops,gym bra,gym bras|αθλητικό σουτιέν
bodysuit|CL||bodysuit,bodysuits,unitard,unitards,leotard,leotards|κορμάκι
co_ord|CL||co ord set,co ord sets,coord set,coord sets,~matching set,~matching sets,~two piece set,~two piece sets|σετ ρούχων
base_layer|CL||base layer,base layers,baselayer,baselayers,compression top,compression tops|ισοθερμική μπλούζα
jersey|CL||football jersey,football jerseys,basketball jersey,basketball jerseys,cycling jersey,cycling jerseys,sports jersey,sports jerseys,~jersey,~jerseys|αθλητική φανέλα
shirt|CL||shirt,shirts|πουκάμισο,πουκάμισα
overshirt|CL||overshirt,overshirts,shacket,shackets|πουκάμισο ζακέτα
polo_shirt|CL|shirt|polo shirt,polo shirts,polo,polos|μπλουζάκι πόλο,μπλουζάκια πόλο,πόλο
sweatshirt|CL||sweatshirt,sweatshirts|φούτερ
hoodie|CL|sweatshirt|hoodie,hoodies,hooded sweatshirt,hooded sweatshirts,hoody,hoodys,hooded top,hooded tops|φούτερ με κουκούλα
quarter_zip|CL|sweatshirt|quarter zip,quarter zips,quarter zip top,quarter zip tops,quarter zip pullover,quarter zip pullovers,quarter zip jumper,quarter zip jumpers,quarter zip sweatshirt,quarter zip sweatshirts,half zip,half zips,half zip top,half zip tops,half zip pullover,half zip pullovers,half zip sweatshirt,half zip sweatshirts|μπλούζα με μισό φερμουάρ
sweater|CL||sweater,sweaters,jumper,jumpers,cardigan,cardigans,polo neck,polo necks,~pullover,~pullovers,sweater vest,sweater vests,knitted vest,knitted vests|πουλόβερ,ζακέτα
dress|CL||dress,dresses|φόρεμα,φορέματα
costume|CL||fancy dress,fancy dress costume,fancy dress costumes,~costume,~costumes|αποκριάτικη στολή,αποκριάτικες στολές,στολή μεταμφίεσης
skirt|CL||skirt,skirts|φούστα,φούστες
skort|CL||skort,skorts|φούστα παντελόνι
shorts|CL||shorts|σορτς,βερμούδα
leggings|CL||leggings,legging|κολάν
tights|CL||tights,running tights,gym tights|καλσόν
underwear|CL||underwear,boxers,briefs,boxer shorts,~boxer|εσώρουχα,μπόξερ,σλιπ
socks|CL||socks|κάλτσες
swimwear|CL||swimwear,swimsuit,swim shorts,bikini,swimming costume,swimming costumes|μαγιό
pyjamas|CL||pyjamas,pajamas,~pjs,pyjama set,pyjama sets|πιτζάμες
dressing_gown|CL||dressing gown,dressing gowns,bathrobe,bathrobes,bath robe,bath robes,hooded robe,hooded robes,~robe,~robes|ρόμπα,ρόμπες,μπουρνούζι
suit|CL||suit,suits,tuxedo,tuxedos|κοστούμι,κουστούμι
jumpsuit|CL||jumpsuit,jumpsuits,playsuit,playsuits,romper,rompers,romper suit,romper suits|ολόσωμη φόρμα,ολόσωμες φόρμες
dungarees|CL||dungarees,dungaree|σαλοπέτα,σαλοπέτες
motorcycle_suit|CL||motorcycle suit,motorcycle suits,motorbike suit,motorbike suits,over suit,over suits,oversuit,oversuits,~leather suit,~leather suits,~leathers|στολή μηχανής,στολές μηχανής
tracksuit|CL||tracksuit,tracksuits,tracksuit set,tracksuit sets|αθλητική φόρμα,αθλητικές φόρμες,σετ φόρμας
safety_vest|CL||hi vis vest,safety vest|γιλέκο ασφαλείας
raincoat|CL|jacket|raincoat,raincoats,rain coat,rain coats,rain jacket,rain jackets|αδιάβροχο
shoes|FO||shoes,shoe,~loafer,~loafers|παπούτσια,παπούτσι
athletic_shoes|FO|shoes|athletic shoes,sneakers,sneaker,trainers,sports shoes|αθλητικά παπούτσια,αθλητικά
running_shoes|FO|athletic_shoes|running shoes,running shoe,running trainers,running trainer|παπούτσια τρεξίματος,παπούτσια για τρέξιμο,αθλητικά παπούτσια για τρέξιμο
boots|FO|shoes|boots,ankle boots|μπότες,μποτάκια
football_boots|FO||football boots,football boot,astro turf boots,astro turf boot,astro boots,indoor football boots,indoor football shoes,football shoes|ποδοσφαιρικά παπούτσια
wellingtons|FO|boots|wellington boots,wellington boot,wellies,~welly,~wellingtons,welly boots,welly boot,rain boots,rain boot|γαλότσες,γαλότσα
ski_boots|FO|boots|ski boots,ski boot,snowboard boots,snowboard boot,snowboarding boots|μπότες σκι
school_shoes|FO|shoes|school shoes,school shoe|σχολικά παπούτσια
formal_shoes|FO|shoes|oxford shoes,oxford shoe,derby shoes,derby shoe,brogues,~brogue,brogue shoes,brogue shoe,formal shoes,formal shoe,dress shoes,dress shoe,smart shoes,smart shoe,monk strap shoes|δετά παπούτσια,επίσημα παπούτσια
mules|FO|shoes|~mules,~mule,mule slippers,mule slipper,mule sandals,mule shoes,suede mules,leather mules,heeled mules,womens mules,mens mules|σαμπό
hiking_boots|FO|boots|hiking boots,walking boots|ορειβατικά μποτάκια,ορειβατικά
hiking_shoes|FO|shoes|hiking shoes,hiking trainers,walking shoes|ορειβατικά παπούτσια
safety_shoes|FO|shoes|safety shoes,safety boots,work shoes,work boots,steel toe cap boot,steel toe cap boots,steel toe boot,steel toe boots,steel toe cap shoe,steel toe cap shoes,safety trainer,safety trainers,work trainer,work trainers|παπούτσια εργασίας,παπούτσια ασφαλείας
sandals|FO|shoes|sandals,sliders,flip flops|σανδάλια,πέδιλα
slippers|FO|shoes|slippers|παντόφλες,σαγιονάρες
insoles|FO||insoles|πάτοι,ανατομικοί πάτοι
watch|JW||watch,watches,wristwatch,wristwatches|ρολόι,ρολόγια,ρολόι χειρός,ρολόγια χειρός
ring|JW||~ring,~rings,gold ring,silver ring,engagement ring,eternity band,eternity bands,wedding band,wedding bands|δαχτυλίδι,δαχτυλίδια
necklace|JW||necklace,necklaces,~pendant,~pendants,~gold chain,~gold chains,~silver chain,~silver chains,~neck chain,~neck chains,~mens chain,~mens chains,~curb chain,~belcher chain,~figaro chain,~snake chain,~cuban chain,~tennis chain,~men chain,choker,chokers|κολιέ,μενταγιόν
locket|JW|necklace|~locket,~lockets,locket necklace,locket necklaces,locket pendant,locket pendants,gold locket,gold lockets,silver locket,silver lockets,heart locket,heart lockets,photo locket|μενταγιόν με φωτογραφία
bracelet|JW||bracelet,bracelets,~bangle,~bangles,~anklet,~anklets,ankle bracelet,ankle bracelets|βραχιόλι,βραχιόλια
earrings|JW||earrings,ear studs,stud earrings,ear cuff,ear cuffs,huggie hoops,huggie hoop,hoop earring|σκουλαρίκια,σκουλαρίκι
charm|JW||~charm,~charms,bracelet charm,bracelet charms|γούρι,γούρια
jewellery_set|JW||jewellery set,jewellery sets,jewelry set,jewelry sets,necklace and earring set,necklace and earring sets,necklace and earrings set,necklace and earrings sets,necklace earring set,necklace earring sets,necklace earrings set,necklace earrings sets,earring and necklace set,earring and necklace sets,earrings and necklace set,earrings and necklace sets,necklace and bracelet set,necklace and bracelet sets,necklace bracelet set,necklace bracelet sets,bracelet and necklace set,bracelet and necklace sets,necklace and ring set,necklace and ring sets,necklace ring set,necklace ring sets,necklace and earrings bundle,necklace and earrings bundles,necklace earrings bundle,necklace earrings bundles|σετ κοσμημάτων
body_jewellery|JW||body jewellery,body jewelry,belly bar,belly bars,belly ring,belly rings,belly button bar,belly button bars,belly button ring,belly button rings,navel bar,navel bars,navel ring,navel rings,nose stud,nose studs,nose ring,nose rings,nose pin,nose pins,nose bone,nose bones,nose screw,nose screws,nose hoop,nose hoops,septum ring,septum rings,septum clicker,septum clickers,labret,labrets,labret stud,labret studs,tongue bar,tongue bars,tongue stud,tongue studs,tragus stud,tragus studs,tragus earring,tragus earrings,cartilage earring,cartilage earrings,cartilage stud,cartilage studs,helix earring,helix earrings,daith ring,daith rings,segment ring,segment rings,ear stretcher,ear stretchers|κοσμήματα σώματος
sunglasses|JW||sunglasses|γυαλιά ηλίου
cufflinks|JW||cufflinks,cufflink,cuff links,cuff link|μανικετόκουμπα,μανικετόκουμπο
brooch|JW||brooch,brooches|καρφίτσα,καρφίτσες
pin_badge|JW||pin badge,pin badges,lapel pin,lapel pins,lapel pin badge,lapel pin badges,enamel pin,enamel pins,badge pin|κονκάρδα,κονκάρδες
jewellery_box|JW||jewellery box,jewellery boxes,jewellery case,jewellery cases,jewelry box,jewelry boxes|κοσμηματοθήκη,κοσμηματοθήκες
scarf|JW||scarf,scarves,scarfs|κασκόλ,φουλάρι
bag|JW||bag,bags|τσάντα,τσάντες
waist_bag|JW|bag|bum bag,bum bags,bumbag,bumbags,waist bag,waist bags,waist pack,waist packs,fanny pack,fanny packs,running belt,running belts,running waist belt|τσαντάκι μέσης,τσαντάκια μέσης
backpack|JW|bag|backpack,backpacks,rucksack|σακίδιο,σακίδιο πλάτης,τσάντα πλάτης
laptop_bag|JW|bag|laptop bag,laptop bags,laptop case,laptop cases,laptop sleeve,laptop sleeves|τσάντα laptop,τσάντα λάπτοπ,θήκη laptop,θήκη λάπτοπ
handbag|JW|bag|handbag,handbags,shoulder bag,crossbody bag,tote bag|τσάντα χειρός,τσάντα ώμου
suitcase|JW||suitcase,suitcases,luggage,suit case,suit cases|βαλίτσα,βαλίτσες
wallet|JW||wallet,wallets,purse|πορτοφόλι,πορτοφόλια
belt|JW||belt,belts|ζώνη,ζώνες
weightlifting_belt|BK||weightlifting belt,weightlifting belts,weight lifting belt,weight lifting belts,lifting belt,lifting belts,gym belt,gym belts,powerlifting belt,powerlifting belts|ζώνη άρσης βαρών,ζώνες άρσης βαρών
hat|JW||hat,hats,~cap,~caps,beanie,hat and scarf,hats and scarves,hat and scarf set,hat and scarf sets,beanie and scarf,beanie and scarf set,beanie hat and scarf,hat scarf,hat scarf set,beanie scarf,beanie scarf set,beanie hat scarf,beanies,golf visor,golf visors,visor cap,visor caps,~visor,~visors,snapback,snapbacks|καπέλο,καπέλα,σκούφος
gloves|JW||gloves|γάντια
ski_gloves|JW|gloves|ski gloves,ski glove,ski mittens,ski mitts,snowboard gloves|γάντια σκι
tablet|CO||tablet,tablets,android tablet,ipad|τάμπλετ,ταμπλέτα υπολογιστή
e_reader|CO||e reader,ebook reader,kindle|ηλεκτρονικός αναγνώστης βιβλίων
graphics_card|CO||graphics card,graphics cards,video card,gpu|κάρτα γραφικών,κάρτες γραφικών
processor|CO||processor,processors,cpu|επεξεργαστής,επεξεργαστές
ram_memory|CO||ram memory,ram module,ram modules,memory module,memory modules,ddr3 ram,ddr4 ram,ddr5 ram,dimm,dimms,sodimm,sodimms,so dimm,so dimms,~sodimm ram,~so dimm ram,~computer memory,~computer ram,~desktop ram,~desktop memory,~laptop ram,~laptop memory,~pc ram,~pc memory,~server ram,~server memory,~gaming ram,~memory ram,~ram|μνήμη ram,μνήμες ram
motherboard|CO||motherboard,motherboards|μητρική,μητρική κάρτα,μητρικές
power_supply|CO||power supply unit,power supply units,psu,psus,pc power supply,~power supply,~power supplies|τροφοδοτικό,τροφοδοτικά
pc_case|CO||pc case,pc cases,computer case,computer cases,tower case|κουτί υπολογιστή
pc_cooling|CO||case fan,case fans,pc fan,pc fans,cpu cooler,cpu coolers,computer cooling system,computer cooling systems,liquid cooler|ανεμιστήρας υπολογιστή,ψύκτρα,ψύξη υπολογιστή
printer_paper|CO||printer paper,copy paper,a4 paper|χαρτί εκτυπωτή,χαρτί φωτοτυπικού,χαρτί a4
ups|CO||ups,uninterruptible power supply|ups αδιάλειπτης παροχής
smart_speaker|AV||smart speaker,smart speakers|έξυπνο ηχείο
drone|AV||drone,drones|ντρόουν
vr_headset|AV||vr headset,vr headsets,virtual reality headset|γυαλιά εικονικής πραγματικότητας
tv_box|AV||tv box,tv boxes,android tv box,android tv boxes,streaming device,tv stick,tv sticks,streaming stick|tv box,tv stick
car_charger|PH|phone_charger|car charger,car chargers|φορτιστής αυτοκινήτου
selfie_stick|PH||selfie stick,~tripod|μπαστούνι selfie,τρίποδο
car_audio|TY||car stereo,car radio,car speakers|ηχοσύστημα αυτοκινήτου,ράδιο αυτοκινήτου
gps_navigator|TY||gps navigator,sat nav,gps|πλοηγός gps,πλοηγός
dishwasher_tablets|KI||dishwasher tablets,dishwasher pods|ταμπλέτες πλυντηρίου πιάτων,κάψουλες πλυντηρίου πιάτων
laundry_detergent|KI||laundry detergent,washing powder,washing liquid,fabric softener,fabric softeners,fabric conditioner,fabric conditioners|απορρυπαντικό ρούχων,σκόνη πλυντηρίου,απορρυπαντικό
knife_set|KI||knife set,kitchen knives,chef knife|σετ μαχαιριών,μαχαίρια κουζίνας,μαχαίρι κουζίνας
cutlery|KI||cutlery,cutlery set|μαχαιροπίρουνα,σετ μαχαιροπίρουνα
dinnerware|KI||dinner set,dinner sets,dinner plates,~plates,dinnerware|σερβίτσιο,πιάτα
glassware|KI||glasses set,drinking glasses,wine glasses,drinking glass,wine glass,pint glass,pint glasses,beer glass,beer glasses,whisky glass,whisky glasses,whiskey glass,whiskey glasses,gin glass,gin glasses,shot glass,shot glasses,champagne flute,champagne flutes,champagne glass,champagne glasses,cocktail glass,cocktail glasses,highball glass,highball glasses,tankard,tankards,hi ball glass,hi ball glasses,martini glass,martini glasses,tumbler glass,tumbler glasses,gin goblet,gin goblets|ποτήρια,σετ ποτηριών
mug|KI||mug,mugs,coffee mug,coffee mugs,travel mug,travel mugs|κούπα,κούπες
coaster|KI||~coaster,~coasters,drinks coaster,drinks coasters,slate coaster,slate coasters,coaster set,coaster sets|σουβέρ
hip_flask|KI||hip flask,hip flasks|φλασκί
water_bottle|KI||water bottle,water bottles,drinks bottle,drinks bottles,vacuum flask,vacuum flasks,thermos flask,thermos flasks|παγούρι,παγούρια
hot_water_bottle|HE||hot water bottle,hot water bottles|θερμοφόρα,θερμοφόρες
water_filter_jug|KI||water filter jug,filter jug|κανάτα φίλτρου νερού
water_filter|KI||water filter system,water filter systems,water filtration system,water filtration systems,under sink water filter,under sink water filters,countertop water filter,countertop water filters,gravity water filter,gravity water filters,~water filter,~water filters|φίλτρο νερού
water_filter_cartridge|KI||water filter cartridge,water filter cartridges,ceramic water filter,ceramic water filters,replacement water filter,replacement water filters|ανταλλακτικό φίλτρο νερού
food_storage|KI||food containers,lunch box,food storage containers|δοχεία φαγητού,φαγητοδοχείο,τάπερ
electric_grill|KI||electric griddle,electric griddles,teppanyaki grill,teppanyaki grills,table top grill,table top grills,tabletop grill,tabletop grills,health grill,health grills,contact grill,contact grills,indoor grill,indoor grills|γκριλιέρα,γκριλιέρες
grill|GA||bbq,bbqs,barbecue,barbecues,barbeque,barbeques,grill,grills,gas grill,gas grills,gas bbq,gas bbqs,charcoal grill,charcoal grills,charcoal bbq,charcoal bbqs|ψησταριά,ψησταριές,μπάρμπεκιου,ψησταριά υγραερίου
garden_furniture|GA||garden furniture,patio furniture,outdoor furniture,garden chairs,~garden table and chair,~garden table and chairs,~garden table and chair set,~garden table and chair sets,~outdoor table and chair,~outdoor table and chairs,~patio table and chair,~patio table and chairs,garden dining set,garden dining sets,garden lounge set,garden lounge sets,garden sofa set,garden sofa sets,garden bistro set,garden bistro sets,garden table set,garden table sets,rattan garden set,rattan garden sets,rattan furniture set,rattan furniture sets,patio set,patio sets,patio dining set,patio dining sets,outdoor dining set,outdoor dining sets,outdoor sofa set,outdoor sofa sets,outdoor lounge set,outdoor lounge sets,bistro set,bistro sets,garden table,garden tables,garden sofa,garden sofas,garden corner sofa,garden corner sofas,sun lounger,sun loungers,sunlounger,sunloungers,garden lounger,garden loungers,~patio,~bistro table and chair,~bistro table and chairs,garden chaise lounge,garden chaise lounges,garden chaise longue,garden chaise longues,outdoor chaise lounge,outdoor chaise lounges,~rattan furniture,~garden chair,~garden bench,~garden benches,~outdoor table,~outdoor tables,~outdoor chair,~outdoor chairs,~outdoor bench,~outdoor benches,~outdoor sofa,~outdoor sofas,~outdoor corner sofa,~outdoor corner sofas,~garden dining table,~garden dining tables,~outdoor dining table,~outdoor dining tables,~garden dining chair,~garden dining chairs,~outdoor dining chair,~outdoor dining chairs,~garden coffee table,~garden coffee tables,~outdoor coffee table,~outdoor coffee tables,~garden side table,~garden side tables,~outdoor side table,~outdoor side tables,~garden storage bench,~garden storage benches,~outdoor storage bench,~outdoor storage benches|έπιπλα κήπου,καρέκλες κήπου,τραπέζι κήπου
parasol|GA||parasol,patio umbrella,sun umbrella,patio umbrellas,garden umbrella,garden umbrellas,~outdoor umbrella,~outdoor umbrellas,beach umbrella,beach umbrellas,cantilever umbrella,cantilever umbrellas,parasols|ομπρέλα βεράντας,ομπρέλα κήπου,ομπρέλα παραλίας
parasol_base|GA||parasol base,parasol bases,umbrella base,umbrella bases,parasol stand,parasol stands,parasol weight,parasol weights|βάση ομπρέλας
garden_swing|GA|garden_furniture|garden swing,garden swings,garden swing seat,garden swing seats,garden swing chair,garden swing chairs,swing chair,swing chairs,swing seat,swing seats,porch swing,porch swings|κούνια κήπου
hammock|GA|garden_furniture|hammock,hammocks|αιώρα,αιώρες
pergola|GA||pergola,pergolas|πέργκολα,πέργκολες
garden_arch|GA||garden arch,garden arches,rose arch,rose arches|αψίδα κήπου
log_splitter|GA||log splitter,log splitters|σχιστήρας ξύλων
pool|GA||swimming pool,above ground pool,paddling pool|πισίνα,φουσκωτή πισίνα
flower_pot|GA||flower pot,flower pots,plant pot,plant pots,planter,planters,planter box,planter boxes,planter bed,planter beds,raised garden bed,raised garden beds,raised bed,raised beds,garden bed,garden beds,flower bed,flower beds,raised flower bed,raised flower beds|γλάστρα,γλάστρες,ζαρντινιέρα,ζαρντινιέρες
greenhouse|GA||greenhouse,greenhouses,polytunnel,polytunnels,cold frame,cold frames|θερμοκήπιο,θερμοκήπια
carport|GA||carport,carports,car port,car ports|στέγαστρο αυτοκινήτου,στέγαστρα αυτοκινήτου
grow_tent|GA||grow tent,grow tents,lighthouse lite,propagator tent,propagator tents,dark propagator,dark propagators|σκηνή καλλιέργειας,σκηνές καλλιέργειας
propagator|GA||propagator,propagators,heated propagator,heated propagators|θερμοκήπιο σποράς
fertiliser|GA||fertiliser,fertilisers,fertilizer,fertilizers,plant food,plant foods,plant feed,plant feeds,plant nutrient,plant nutrients,lawn feed,lawn feeds,tomato feed,tomato feeds,tomato food,tomato foods|λίπασμα,λιπάσματα
compost|GA||~compost,~composts,potting compost,potting soil,potting mix,multi purpose compost,coco coir,rockwool cube,rockwool cubes|φυτόχωμα,χώμα για γλάστρες
composter|GA||compost bin,compost bins,composter,composters|κομποστοποιητής
grow_light|GA|lamp|grow light,grow lights,led grow light,led grow lights|φωτιστικό ανάπτυξης φυτών
hydroponic_system|GA||hydroponic system,hydroponic systems,hydroponics kit,hydroponics kits,hydroponic kit,hydroponic kits,oxypot,oxypots,flood and drain system,flood and drain systems,flood drain system,flood drain systems,autopot system,autopot systems,easyfeed system,alien rain,alien aero|υδροπονικό σύστημα,υδροπονικά συστήματα
gazebo|GA||gazebo,gazebos,marquee,marquees,party tent,party tents|κιόσκι,κιόσκια
golf_towel|BK|towels|golf towel,golf towels|πετσέτα γκολφ,πετσέτες γκολφ
towels|FU||towel,towels,bath towel,beach towel|πετσέτα,πετσέτες,πετσέτα μπάνιου,πετσέτα θαλάσσης
bedding|FU||bedding,bedding set,bedding sets,bed in a bag,bed in a bags|κλινοσκεπάσματα,είδη κρεβατιού
bed_linen|FU|bedding|bed sheets,bed linen,duvet cover,~sheets,quilt cover,quilt covers,quilt cover set,quilt cover sets,~duvet set,~duvet sets,duvet cover set,duvet cover sets,duvet covers,bed sheet,fitted sheet,fitted sheets,flat sheet,flat sheets,fitted bed sheet,fitted bed sheets|σεντόνια,σετ σεντόνια,παπλωματοθήκη
pillowcase|FU|bed_linen|~pillowcase,~pillowcases,~pillow case,~pillow cases,pillowcase pair,pillowcase pairs,pair of pillowcases,housewife pillowcase,housewife pillowcases,oxford pillowcase,oxford pillowcases,silk pillowcase,silk pillowcases,satin pillowcase,satin pillowcases|μαξιλαροθήκη,μαξιλαροθήκες
bedroom_set|FU||bedroom set,bedroom sets,bedroom furniture set,bedroom furniture sets|σετ κρεβατοκάμαρας
pillow|FU|bedding|pillow,pillows|μαξιλάρι,μαξιλάρια
duvet|FU|bedding|duvet,duvets,quilt,comforter|πάπλωμα,παπλώματα,κουβέρτα
bedspread|FU|bedding|bedspread,bedspreads,coverlet,coverlets|κουβερλί
curtains|FU||curtains,curtain,net curtain,net curtains,voile curtain,voile curtains,voile panel,voile panels,~voile,~voiles,~drapes|κουρτίνες,κουρτίνα
window_blind|FU||blinds,window blind,window blinds,roller blind,roller blinds,roman blind,roman blinds,venetian blind,venetian blinds,vertical blind,vertical blinds,blackout blind,blackout blinds,pleated blind,pleated blinds,skylight blind,skylight blinds,zebra blind,zebra blinds,day and night blind,day and night blinds,bamboo blind,bamboo blinds,wooden blind,wooden blinds,honeycomb blind,honeycomb blinds,~blind|στόρια,στόρι,ρόλερ,ρολοκουρτίνα,ρολοκουρτίνες
rug|FU||rug,rugs,carpet|χαλί,χαλιά
bath_mat|FU||bath mat,bath mats,bathmat,bathmats,bath rug,bath rugs,shower mat,shower mats|πατάκι μπάνιου,πατάκια μπάνιου
vehicle_mirror|CP||wing mirror,wing mirrors,rear view mirror,rear view mirrors,rearview mirror,rearview mirrors,towing mirror,towing mirrors,car mirror,car mirrors,blind spot mirror,blind spot mirrors,motorcycle mirror,motorcycle mirrors|καθρέφτης αυτοκινήτου,καθρέφτες αυτοκινήτου
mirror|FU||mirror,mirrors,wall mirror|καθρέφτης,καθρέφτες
photo_frame|FU||photo frame,photo frames,picture frame,picture frames,~frames|κορνίζα,κορνίζες
candle|FU||~candle,~candles,scented candle,scented candles,tea light,tea lights,tealight,tealights|κερί,κεριά,αρωματικό κερί
wall_clock|FU||wall clock,alarm clock,mantel clock,grandfather clock,~clock,~clocks|ρολόι τοίχου,ξυπνητήρι
baby_bottle|BK||baby bottle,baby bottles,feeding bottle|μπιμπερό
breast_pump|BK||breast pump|θήλαστρο
pet_carrier|BK||pet carrier,dog carrier,cat carrier|τσάντα μεταφοράς κατοικιδίου,κλουβί μεταφοράς
cat_litter|BK||cat litter,litter box|άμμος γάτας,τουαλέτα γάτας
aquarium|BK||aquarium,fish tank|ενυδρείο
building_blocks|BK||building blocks,building block set,building block sets,building bricks|τουβλάκια
lego|BK|building_blocks|lego|λέγκο
board_game|BK||board game,board games|επιτραπέζιο,επιτραπέζια,επιτραπέζιο παιχνίδι
dartboard|BK||dartboard,dartboards,dart board,dart boards|στόχος για βελάκια
playset|BK||swing and slide set,swing and slide sets,slide and swing set,climbing frame,climbing frames,kids slide,kids slides,toddler slide,toddler slides,garden slide,garden slides,swing set,swing sets,climber playset,outdoor playset,toddler playset,kids swing,kids swings,toddler swing,toddler swings,childrens swing,childrens swings,kid slide,kid swing,kids swing and slide,swing and slide,slide and swing,childrens slide,childrens slides,children slide,children swing,slide for kids,swing for kids|τσουλήθρα,τσουλήθρες
sandpit|BK||sandpit,sandpits,sand pit,sand pits,sandbox,sandboxes,sand and water table,sand and water tables,sand water table,sand water tables,sand and water pit,sand and water pits|αμμοδόχος
playhouse|BK||playhouse,playhouses,wooden playhouse,kids playhouse,wendy house,wendy houses|σπιτάκι κήπου
jigsaw_puzzle|BK||jigsaw puzzle,jigsaw puzzles,piece puzzle,piece puzzles,3d puzzle,3d puzzles,~puzzle,~puzzles,puzzle kit,puzzle kits|παζλ
card_game|BK||card game,card games,playing cards,deck of cards|παιχνίδι με κάρτες,παιχνίδια με κάρτες
doll|BK||doll,dolls|κούκλα,κούκλες
kettlebell|BK||kettlebell,kettlebells|kettlebell
medicine_ball|BK||medicine ball,medicine balls,slam ball,slam balls|μπάλα με βάρος,μπάλες με βάρος
weight_bench|BK||weight bench,gym bench,weights bench,weights benches|πάγκος γυμναστικής
power_rack|BK||squat rack,squat racks,power rack,power racks,squat stand,squat stands,half rack,half racks|ορθοστάτης βαρών
weight_rack|BK||weight rack,weight racks,weight plate rack,weight plate racks,plate rack for weights,dumbbell rack,dumbbell racks,kettlebell rack,kettlebell racks,weight storage rack,weight storage racks|ράφι για βάρη
multi_gym|BK||multi gym,multi gyms,multigym,multigyms|πολυόργανο γυμναστικής
hand_grips|BK||hand grip,hand grips,hand gripper,hand grippers,grip strengthener,grip strengtheners|όργανο λαβής
aerobic_step|BK||aerobic step,aerobic steps,exercise step,exercise steps,aerobic stepper,aerobic steppers|σκαλοπάτι γυμναστικής
compass|BK||~compass,~compasses,sundial compass,sundial compasses,navigation compass|πυξίδα,πυξίδες
shin_guards|BK||shin guard,shin guards,shin pad,shin pads|επικαλαμίδες
golf_club|BK||golf clubs,golf club|μπαστούνια γκολφ,μπαστούνι γκολφ
golf_driver|BK|golf_club|golf driver,golf drivers,degree driver,degree drivers|ντράιβερ γκολφ
fairway_wood|BK|golf_club|fairway wood,fairway woods,golf fairway wood,golf fairway woods,golf wood,golf woods|ξύλα γκολφ
golf_hybrid|BK|golf_club|golf hybrid,golf hybrids,golf hybrid club,golf hybrid clubs,golf rescue,golf rescues,golf rescue club,golf rescue clubs|υβριδικά μπαστούνια γκολφ
golf_irons|BK|golf_club|golf irons,golf iron,golf iron set,golf iron sets|σίδερα γκολφ
golf_wedge|BK|golf_club|golf wedge,golf wedges,sand wedge,sand wedges,lob wedge,lob wedges,gap wedge,gap wedges,pitching wedge,pitching wedges,degree wedge,degree wedges|γουέτζ γκολφ
golf_chipper|BK|golf_club|golf chipper,golf chippers|τσίπερ γκολφ
putter|BK|golf_club|putter,putters,golf putter,golf putters|πάτερ γκολφ
golf_set|BK|golf_club|golf club set,golf club sets,golf clubs set,golf package set,golf package sets,~golf set,~golf sets,~set of golf clubs|σετ γκολφ
golf_balls|BK||golf balls,golf ball|μπάλες γκολφ,μπαλάκια γκολφ
golf_bag|BK||golf bag,golf bags,golf stand bag,golf stand bags,golf cart bag,golf cart bags,golf trolley bag,golf trolley bags,golf carry bag,golf carry bags,golf club bag,golf club bags,~stand bag,~stand bags,~cart bag,~cart bags|τσάντα γκολφ,τσάντες γκολφ
golf_travel_cover|BK||golf travel cover,golf travel covers,golf travel bag,golf travel bags,golf flight bag,golf flight bags,golf flight cover,golf bag cover,golf bag covers,golf bag travel cover,golf bag travel covers,golf club travel bag,golf club travel bags,golf bag rain cover,golf bag rain covers,golf rain cover|κάλυμμα ταξιδιού για τσάντα γκολφ
golf_trolley|BK||golf trolley,golf trolleys,golf push trolley,golf push trolleys,golf pull trolley,golf electric trolley,golf electric trolleys,golf push cart,golf push carts,~push trolley,~push trolleys|τρόλεϊ γκολφ,καρότσι γκολφ
golf_glove|BK||golf gloves,golf glove|γάντι γκολφ,γάντια γκολφ
golf_headcover|BK||golf headcover,golf headcovers,golf head cover,golf head covers,golf club cover,golf club covers,headcover,headcovers,driver headcover,driver headcovers,putter headcover,putter headcovers,putter cover,putter covers|καλύμματα μπαστουνιών γκολφ
golf_grip|BK||golf grips,golf grip,golf club grip,golf club grips,putter grip,putter grips|λαβές γκολφ
golf_rangefinder|BK||golf rangefinder,golf rangefinders,golf range finder,golf range finders,golf laser,golf gps,~rangefinder,~rangefinders,~range finder,~range finders|αποστασιόμετρο γκολφ
golf_launch_monitor|BK||golf launch monitor,golf launch monitors,launch monitor,launch monitors,golf simulator,golf simulators|προσομοιωτής γκολφ
golf_mat|BK||golf putting mat,golf putting mats,putting mat,putting mats,golf mat,golf mats,golf practice mat,golf practice mats,golf hitting mat,golf hitting mats,putting green,golf putting green,golf putting greens,putting greens|χαλάκι γκολφ
golf_training_aid|BK||golf training aid,golf training aids,golf alignment stick,golf alignment sticks,alignment stick,alignment sticks,golf swing trainer,golf swing trainers,golf practice aid,golf practice aids|βοήθημα εξάσκησης γκολφ
golf_net|BK||golf net,golf nets,golf practice net,golf practice nets,golf hitting net,golf hitting nets|δίχτυ γκολφ
golf_tees|BK||golf tees,golf tee|καρφάκια γκολφ
golf_ball_retriever|BK||golf ball retriever,golf ball retrievers,ball retriever,ball retrievers|μαζευτήρι για μπάλες γκολφ
golf_ball_marker|BK||golf ball marker,golf ball markers,ball marker,ball markers|σημάδι για μπάλα γκολφ
resistance_band|BK||resistance bands,resistance band,exercise bands,exercise band,resistance tube,resistance tubes,power tube,power tubes,resistance loop,resistance loops,~power band,~power bands,~workout bands,resistance band light,resistance tube light,pilates band,pilates bands,resistance band medium,resistance band heavy|λάστιχα γυμναστικής,λάστιχο γυμναστικής
skipping_rope|BK||skipping rope,skipping ropes,jump rope,jump ropes,speed rope,speed ropes|σχοινάκι,σχοινάκια
foam_roller|BK||foam roller,foam rollers|κύλινδρος μασάζ
ankle_weights|BK||ankle weights,ankle weight,wrist weights,wrist weight,ankle wrist weights|βάρη αστραγάλων
gym_ball|BK||gym ball,gym balls,exercise ball,exercise balls,yoga ball,yoga balls,stability ball,stability balls,swiss ball,swiss balls,pilates ball,pilates balls|μπάλα γυμναστικής
pull_up_bar|BK||pull up bar,pull up bars,chin up bar,chin up bars,push up bars,push up bar|μονόζυγο
rowing_machine|BK||rowing machine,rowing machines|κωπηλατική
yoga_block|BK||yoga block,yoga blocks,yoga brick,yoga bricks|τουβλάκι γιόγκα
tennis_racket|BK||tennis racket,tennis rackets,tennis racquet,tennis racquets|ρακέτα τένις,ρακέτες τένις
squash_racket|BK||squash racket,squash rackets,squash racquet,squash racquets|ρακέτα σκουός
trampoline|BK||trampoline,trampolines|τραμπολίνο,τραμπολίνα
paddle_board|BK||paddle board,paddle boards,paddleboard,paddleboards,sup board,sup boards|σανίδα sup,σανίδες sup
kayak|BK||kayak,kayaks|καγιάκ
dice|BK||dice,dice set,dice sets|ζάρια
dice_tray|BK||dice tower,dice towers,dice tray,dice trays,dice bag,dice bags,dice vault,dice vaults,dice box,dice boxes|πύργος ζαριών
football|BK||football,soccer ball,~ball|μπάλα,μπάλες,μπάλα ποδοσφαίρου
basketball|BK||basketball,basketballs|μπάλα μπάσκετ,μπάλες μπάσκετ
basketball_hoop|BK||basketball hoop,basketball hoops,basketball net,basketball nets|μπασκέτα,μπασκέτες
football_goal|BK||football goal,football goals,football net,football nets,soccer goal,soccer goals|τέρμα ποδοσφαίρου,τέρματα ποδοσφαίρου
game_table|BK||game table,game tables,games table,games tables,football table,football tables,foosball table,foosball tables,table football,pool table,pool tables,snooker table,snooker tables,billiard table,billiard tables,air hockey table,air hockey tables,table tennis table,table tennis tables,ping pong table,ping pong tables,poker table,poker tables,card table,card tables,casino table,casino tables,blackjack table,blackjack tables|ποδοσφαιράκι,τραπέζι ποδοσφαιράκι,μπιλιάρδο,τραπέζι μπιλιάρδου,τραπέζι πινγκ πονγκ,τραπέζι πόκερ
makeup|BE||makeup,foundation,mascara,lipstick|μακιγιάζ,μέικαπ,κραγιόν,μάσκαρα
nail_polish|BE||nail polish,nail varnish,nail varnishes|βερνίκι νυχιών,μανό
hair_brush|BE||hair brush,hairbrush,comb|βούρτσα μαλλιών,χτένα
razor_blades|BE||razor blades,razor cartridges|ξυραφάκια,λεπίδες ξυρίσματος
deodorant|BE||deodorant,antiperspirant|αποσμητικό,αποσμητικά
hearing_aid|HE||hearing aid,hearing amplifier|ακουστικό βαρηκοΐας,ακουστικά βαρηκοΐας
wheelchair|HE||wheelchair,rollator,walking frame|αναπηρικό αμαξίδιο,περιπατητήρας
shower_seat|HE||shower seat,shower seats,shower chair,shower chairs,shower stool,shower stools,bath seat,bath seats,bath chair,bath chairs|κάθισμα μπάνιου,καρέκλα μπάνιου,κάθισμα ντουζιέρας
face_mask|HE||face mask,face masks|μάσκα προσώπου,μάσκες προσώπου
meat_grinder|KI||meat grinder,meat grinders,meat mincer,meat mincers,~mincer,~mincers|κρεατομηχανή,κρεατομηχανές
reading_glasses|JW||reading glasses|γυαλιά πρεσβυωπίας
coffee_grinder|KI||coffee grinder,coffee grinders,coffee bean grinder,coffee bean grinders,burr grinder,burr grinders,burr coffee grinder,burr coffee grinders|μύλος καφέ,μύλοι καφέ
hair_curler|BE||curling iron,curling irons,curling tong,curling tongs,curling wand,curling wands,hair curler,hair curlers,hair tongs,hair waver|ψαλίδι μαλλιών,ψαλίδια μαλλιών
bird_feeder|GA||bird feeder,bird feeders,bird table,bird tables,bird house,bird houses,birdhouse,birdhouses,bird bath,bird baths,nest box,nest boxes|ταΐστρα πουλιών,ταΐστρες πουλιών
life_jacket|BK||life jacket,life jackets,lifejacket,lifejackets,buoyancy aid,buoyancy aids,life vest,life vests|σωσίβιο,σωσίβια
tea|KI||tea bag,tea bags,teabag,teabags,loose leaf tea,~green tea,~herbal tea|τσάι
coffee|KI||~coffee beans,~coffee bean,~ground coffee,~instant coffee,~coffee pods,~coffee capsules|κόκκοι καφέ
bakeware|KI||bakeware,baking tray,baking trays,baking sheet,baking sheets,baking tin,baking tins,oven tray,oven trays,roasting tin,roasting tins,roasting tray,roasting trays,cake tin,cake tins,muffin tin,muffin tins,loaf tin,loaf tins|ταψί,ταψιά
watering_can|GA||watering can,watering cans|ποτιστήρι,ποτιστήρια
mobility_scooter|HE||mobility scooter,mobility scooters|σκούτερ αναπηρίας
camping_stove|BK||camping stove,camping stoves,camp stove,camp stoves,gas camping stove|γκαζάκι κάμπινγκ
printer_3d|CO||3d printer,3d printers|τρισδιάστατος εκτυπωτής
rugby_ball|BK||rugby ball,rugby balls|μπάλα ράγκμπι
airbed|FU||air bed,air beds,airbed,airbeds,air mattress,air mattresses,inflatable bed,inflatable beds,inflatable mattress,inflatable mattresses,blow up bed,blow up beds|φουσκωτό στρώμα,φουσκωτά στρώματα
radio|AV||~radio,~radios,dab radio,dab radios,digital radio,digital radios,clock radio,clock radios,portable radio,portable radios,fm radio,fm radios|ραδιόφωνο,ραδιόφωνα
train_set|BK|toy|train set,train sets,model train,model trains,toy train,toy trains|τρενάκι,τρενάκια
plug_socket|HT||~plug socket,~plug sockets,~power socket,~power sockets,~usb socket,~usb sockets,electrical socket,electrical sockets,~wall socket,~wall sockets|πρίζα,πρίζες
metal_detector|BK||metal detector,metal detectors|ανιχνευτής μετάλλων
decanter|KI||~decanter,~decanters,whisky decanter,whisky decanters,whiskey decanter,whiskey decanters,wine decanter,wine decanters|καράφα,καράφες
teapot|KI||~teapot,~teapots,~tea pot,~tea pots,ceramic teapot,glass teapot|τσαγιέρα,τσαγιέρες
wall_art|FU||~wall art,canvas art,~canvas print,~canvas prints,wall print,wall prints,wall poster,wall posters,art print,art prints,framed print,framed prints,~poster,~posters,~painting,~paintings|αφίσα,αφίσες,πίνακας ζωγραφικής,πίνακες ζωγραφικής
heels|FO|shoes|heels,high heels,high heel shoes,high heeled shoes,heeled shoes,heeled sandals,stilettos,court shoes|ψηλοτάκουνα,ψηλά τακούνια
laminator|CO||~laminator,~laminators,laminating machine,laminating machines,a4 laminator,a4 laminators,a3 laminator|πλαστικοποιητής
notebook|CO||~notebook,~notebooks,~notepad,~notepads,~journal,~journals,writing pad,writing pads|σημειωματάριο,σημειωματάρια
diary|CO||~diary,~diaries,desk diary,desk diaries|ημερολόγιο,ημερολόγια
cabinet_handle|HT||cabinet handle,cabinet handles,cupboard handle,cupboard handles,drawer handle,drawer handles,cabinet knob,cabinet knobs,drawer knob,drawer knobs,cupboard knob,cupboard knobs|πόμολο ντουλαπιού,πόμολα ντουλαπιών
pencil_sharpener|CO||pencil sharpener,pencil sharpeners|ξύστρα μολυβιών
changing_bag|BK|bag|changing bag,changing bags,baby changing bag,baby changing bags,nappy bag,nappy bags|τσάντα αλλαγής
oven_gloves|KI||oven glove,oven gloves,oven mitt,oven mitts|γάντια φούρνου
tea_towel|KI||tea towel,tea towels|πετσέτα κουζίνας,πετσέτες κουζίνας
laptop_stand|CO||laptop stand,laptop stands,laptop riser,laptop risers|βάση λάπτοπ
mouse_mat|CO||mouse mat,mouse mats,mouse pad,mouse pads,mousepad,mousepads,desk mat,desk mats|μαξιλαράκι ποντικιού
makeup_bag|JW|bag|makeup bag,makeup bags,make up bag,make up bags,cosmetic bag,cosmetic bags,toiletry bag,toiletry bags,wash bag,wash bags|νεσεσέρ
vase|FU||vase,vases,flower vase,flower vases|βάζο,βάζα
umbrella|JW||~umbrella,~umbrellas,golf umbrella,golf umbrellas,folding umbrella,folding umbrellas,walking umbrella,walking umbrellas|ομπρέλα βροχής,ομπρέλες βροχής
tie|CL||~tie,~ties,necktie,neckties,neck tie,neck ties,silk tie,silk ties,bow tie,bow ties|γραβάτα,γραβάτες,παπιγιόν
trouser_braces|CL||trouser braces,~braces,clip on braces|τιράντες
sink|FU||~sink,~sinks,kitchen sink,kitchen sinks,belfast sink,belfast sinks,bathroom sink,bathroom sinks,wash basin,wash basins|νεροχύτης,νεροχύτες,νιπτήρας,νιπτήρες
generator|PT||~generator,~generators,inverter generator,inverter generators,petrol generator,petrol generators,diesel generator,diesel generators,portable generator,portable generators|γεννήτρια,γεννήτριες
axe|HT||~axe,~axes,hand axe,hand axes,felling axe,felling axes,splitting axe,splitting axes,hatchet,hatchets,splitting maul,splitting mauls|τσεκούρι,τσεκούρια
solar_panel|GA||solar panel,solar panels|φωτοβολταϊκό πάνελ,φωτοβολταϊκά πάνελ
hot_tub|GA||hot tub,hot tubs,inflatable hot tub,inflatable hot tubs,jacuzzi,jacuzzis|υδρομασάζ
drum_kit|AV||drum kit,drum kits,drum set,drum sets|ντραμς
chess_set|BK||chess set,chess sets,chess board,chess boards,chessboard,chessboards|σκάκι
sewing_machine|HA||sewing machine,sewing machines|ραπτομηχανή,ραπτομηχανές
record_player|AV||record player,record players,turntable,turntables,vinyl player,vinyl players|πικάπ
vinyl_record|AV||vinyl record,vinyl records,~vinyl album,~vinyl albums,~vinyl lp,~vinyl lps|δίσκος βινυλίου,δίσκοι βινυλίου
headphone_stand|AV||~headphone stand,~headphone stands,~headset stand,~headset stands,~headphone holder,~headphone holders,~headset holder,~headset holders|βάση ακουστικών
security_camera|AV||security camera,security cameras,~cctv,cctv camera,cctv cameras,~cctv system,~cctv systems,~cctv kit,ip camera,ip cameras,surveillance camera,surveillance cameras,~home security camera,~home security cameras|κάμερα ασφαλείας,κάμερες ασφαλείας
lampshade|FU||~lampshade,~lampshades,~lamp shade,~lamp shades,~light shade,~light shades,~ceiling light shade,~ceiling light shades,~pendant light shade,~pendant light shades,~table lamp shade,~table lamp shades|αμπαζούρ
dolls_house|BK|toy|dolls house,dolls houses,doll house,doll houses,dollhouse,dollhouses|κουκλόσπιτο,κουκλόσπιτα
rc_car|BK|toy|remote control car,remote control cars,remote controlled car,remote controlled cars,rc car,rc cars,radio controlled car,radio controlled cars|τηλεκατευθυνόμενο αυτοκίνητο
blanket|FU|bedding|~blanket,~blankets,fleece blanket,fleece blankets,throw blanket,throw blankets,electric blanket,electric blankets,heated blanket,heated blankets,weighted blanket,weighted blankets,heated throw,heated throws,~throw,~throws,~sofa throw,~sofa throws,~bed throw,~bed throws|ριχτάρι,ριχτάρια,ηλεκτρική κουβέρτα,ηλεκτρικές κουβέρτες
cushion_cover|FU|cushion|cushion cover,cushion covers,scatter cushion cover,scatter cushion covers,throw pillow cover,throw pillow covers|θήκη μαξιλαριού διακοσμητική,θήκες για διακοσμητικά μαξιλάρια
cushion|FU||~cushion,~cushions,scatter cushion,scatter cushions,throw pillow,throw pillows,decorative pillow,decorative pillows,~sofa cushion,~sofa cushions,~seat cushion,~seat cushions,~garden cushion,~garden cushions|μαξιλάρα,μαξιλάρες,διακοσμητικό μαξιλάρι,διακοσμητικά μαξιλάρια
flower_bulbs|GA||flower bulb,flower bulbs,tulip bulb,tulip bulbs,daffodil bulb,daffodil bulbs,spring bulb,spring bulbs,plant bulb,plant bulbs|βολβοί λουλουδιών
guitar|AV||~guitar,~guitars,acoustic guitar,acoustic guitars,electric guitar,electric guitars,bass guitar,bass guitars,classical guitar,classical guitars,ukulele,ukuleles|κιθάρα,κιθάρες
darts|BK||~darts,~dart,~dart set,~dart sets,~darts set,~darts sets,dart flight,dart flights|βελάκια
poker_set|BK||poker set,poker sets,poker chip,poker chips,poker chip set,poker chip sets|σετ πόκερ,μάρκες πόκερ
sledge|BK||~sledge,~sledges,snow sledge,snow sledges,~sled,~sleds,toboggan,toboggans|έλκηθρο,έλκηθρα
drinks|KI||~whisky,~whiskey,~vodka,~gin,~rum,~tequila,~brandy,~cognac,~bourbon,~champagne,~prosecco,~beer,~beers,~lager,~cider,~wine,~wines,~red wine,~white wine,~rose wine,~sparkling wine|αλκοολούχα ποτά
thermostat|HA||~thermostat,~thermostats,room thermostat,room thermostats,smart thermostat,smart thermostats,wireless thermostat,wireless thermostats|θερμοστάτης,θερμοστάτες
filament|CO||~filament,~filaments,pla filament,petg filament,3d printer filament|νήμα εκτυπωτή
christmas_tree|FU||~christmas tree,~christmas trees,~xmas tree,~xmas trees,artificial christmas tree,artificial christmas trees|χριστουγεννιάτικο δέντρο,χριστουγεννιάτικα δέντρα
key_ring|JW||~key ring,~key rings,~keyring,~keyrings,~key chain,~key chains,~keychain,~keychains,~key fob,~key fobs|μπρελόκ
curtain_rail|FU||curtain ring,curtain rings,curtain pole,curtain poles,curtain rail,curtain rails,curtain track,curtain tracks,curtain rod,curtain rods,curtain hook,curtain hooks|κουρτινόξυλο,κουρτινόξυλα
napkin_ring|KI||napkin ring,napkin rings|δαχτυλίδι πετσέτας
swim_ring|BK||swim ring,swim rings,~rubber ring,~rubber rings,pool float,pool floats|κουλούρα θαλάσσης
ring_light|AV||~ring light,~ring lights,selfie ring light,selfie light,selfie lights|φωτιστικό δαχτυλίδι
doorbell|HE||doorbell,doorbells,door bell,door bells,video doorbell,video doorbells,ring doorbell,ring doorbells,door chime,door chimes|κουδούνι πόρτας,κουδούνια πόρτας
cable_ties|HT||cable tie,cable ties,zip tie,zip ties|δεματικό καλωδίων,δεματικά καλωδίων
wall_plug|HT||~wall plug,~wall plugs,rawl plug,rawl plugs,rawlplug,rawlplugs,plasterboard fixing,plasterboard fixings|ούπα
hair_accessories|JW||hair tie,hair ties,hair band,hair bands,hairband,hairbands,hair clip,hair clips,hair slide,hair slides,hair bow,hair bows,hair claw,hair claws,hair grip,hair grips,hair pin,hair pins,scrunchie,scrunchies,hair accessory,hair accessories,~headband,~headbands|κοκαλάκι μαλλιών,κοκαλάκια μαλλιών
musical_keyboard|AV||musical keyboard,musical keyboards,piano keyboard,piano keyboards,keyboard piano,keyboard pianos,digital piano,digital pianos,electric piano,electric pianos,midi keyboard,midi keyboards,midi controller,midi controllers,~piano,~pianos,synthesiser,synthesisers,synthesizer,synthesizers|πιάνο,αρμόνιο
audio_mixer|AV||audio mixer,audio mixers,mixing desk,mixing desks,mixing console,mixing consoles,dj mixer,dj mixers,dj controller,dj controllers,dj deck,dj decks|κονσόλα ήχου
wedding_dress|CL|dress|wedding dress,wedding dresses,wedding gown,wedding gowns,bridal dress,bridal dresses,bridal gown,bridal gowns|νυφικό,νυφικά
hanger|FU||coat hanger,coat hangers,clothes hanger,clothes hangers,trouser hanger,trouser hangers|κρεμάστρα ρούχων,κρεμάστρες ρούχων
coat_hook|FU||coat hook,coat hooks,wall hook,wall hooks,door hook,door hooks|γάντζος τοίχου,γάντζοι τοίχου
watch_strap|JW||~watch strap,~watch straps,~watch band,~watch bands|λουράκι ρολογιού,λουράκια ρολογιού
watch_box|JW||~watch box,~watch boxes,~watch case,~watch cases,~watch winder,~watch winders|κουτί ρολογιών,κουτιά ρολογιών
trouser_press|HA||trouser press,trouser presses|πρέσα παντελονιών
mattress_protector|FU|bedding|~mattress protector,~mattress protectors,~mattress cover,~mattress covers|προστατευτικό στρώματος,προστατευτικά στρώματος
radiator_cover|FU||~radiator cover,~radiator covers|κάλυμμα καλοριφέρ,καλύμματα καλοριφέρ
fridge_magnet|KI||fridge magnet,fridge magnets|μαγνητάκι ψυγείου,μαγνητάκια ψυγείου
bin_bags|KI||bin bag,bin bags,bin liner,bin liners,freezer bag,freezer bags,sandwich bag,sandwich bags,food bag,food bags,refuse sack,refuse sacks|σακούλες σκουπιδιών
gift_wrap|CO||~gift bag,~gift bags,~gift box,~gift boxes,wrapping paper,~gift wrap,~tissue paper|χαρτί περιτυλίγματος,συσκευασία δώρου
cool_box|BK||cool bag,cool bags,cool box,cool boxes,coolbox,coolboxes,cooler bag,cooler bags,cooler box,cooler boxes,ice box,ice boxes|φορητό ψυγείο,φορητά ψυγεία
camera_bag|AV||~camera bag,~camera bags,~camera case,~camera cases|τσάντα φωτογραφικής μηχανής
shower_enclosure|FU||~shower screen,~shower screens,~shower door,~shower doors,shower enclosure,shower enclosures,shower cubicle,shower cubicles,shower tray,shower trays|καμπίνα ντους,καμπίνες ντους,ντουζιέρα
shower_curtain|FU||shower curtain,shower curtains|κουρτίνα μπάνιου,κουρτίνες μπάνιου
bathtub|FU||bath tub,bath tubs,bathtub,bathtubs,freestanding bath,freestanding baths,bath panel,bath panels|μπανιέρα,μπανιέρες
toilet|FU||~toilet,~toilets,toilet seat,toilet seats|λεκάνη τουαλέτας,καπάκι τουαλέτας
toilet_roll|KI||toilet roll,toilet rolls,toilet paper,toilet tissue,loo roll,loo rolls,kitchen roll,kitchen rolls|χαρτί υγείας,χαρτί κουζίνας
hard_hat|HT||hard hat,hard hats,safety helmet,safety helmets|κράνος εργασίας,κράνη εργασίας
number_plate|CP||number plate,number plates|πινακίδα κυκλοφορίας
fan_belt|CP||fan belt,fan belts,drive belt,drive belts|ιμάντας κίνησης
nail_lamp|BE||~nail lamp,~nail lamps,~uv nail lamp,~uv nail lamps,~gel nail lamp|λάμπα νυχιών
doormat|FU||door mat,door mats,doormat,doormats,welcome mat,welcome mats|χαλάκι εισόδου,χαλάκια εισόδου
fence|GA||~fence,~fences,fence panel,fence panels,~fencing,garden fence,garden fences,garden fencing|φράχτης κήπου,φράχτες κήπου
trellis|GA||~trellis,~trellises,garden trellis,garden trellises|καφασωτό κήπου
door|HT||~door,~doors,~internal door,~internal doors,~interior door,~interior doors,~front door,~front doors,~composite door,~composite doors,~barn door,~barn doors,~patio door,~patio doors,~sliding door,~sliding doors|πόρτα,πόρτες
tiles|HT||~tile,~tiles,wall tile,wall tiles,floor tile,floor tiles,bathroom tile,bathroom tiles,kitchen tile,kitchen tiles|πλακάκια
wallpaper|HT||~wallpaper,~wallpapers|ταπετσαρία τοίχου
tape|HT||~tape,~tapes,duct tape,gaffer tape,masking tape,parcel tape,packing tape,electrical tape,insulation tape,insulating tape,double sided tape|κολλητική ταινία,μονωτική ταινία
basket|FU||~basket,~baskets,storage basket,storage baskets,wicker basket,wicker baskets,log basket,log baskets|καλάθι,καλάθια
laundry_basket|FU||laundry basket,laundry baskets,washing basket,washing baskets,laundry bin,laundry bins,laundry hamper,laundry hampers|καλάθι άπλυτων,καλάθια άπλυτων
hanging_basket|GA||hanging basket,hanging baskets|κρεμαστό καλάθι,κρεμαστά καλάθια
picnic_basket|KI||picnic basket,picnic baskets,picnic hamper,picnic hampers|καλάθι πικνίκ,καλάθια πικνίκ
bowl|KI||~bowl,~bowls,mixing bowl,mixing bowls,salad bowl,salad bowls,cereal bowl,cereal bowls,pasta bowl,pasta bowls,fruit bowl,fruit bowls,serving bowl,serving bowls|μπολ
serving_tray|KI||~tray,~trays,serving tray,serving trays,tea tray,tea trays,lap tray,lap trays,breakfast tray,breakfast trays|δίσκος σερβιρίσματος,δίσκοι σερβιρίσματος
kitchen_island|FU||~kitchen island,~kitchen islands|νησίδα κουζίνας
coffee_filter|KI||~coffee filter,~coffee filters,~coffee filter paper,~coffee filter papers|φίλτρα καφέ
shutters|FU||~shutter,~shutters,~window shutter,~window shutters,plantation shutters|παντζούρια
flowers|GA||~flowers,~bouquet,~bouquets,flower bouquet,flower bouquets,flowers bouquet,fresh flowers,cut flowers,fresh cut flowers,flower delivery,~artificial flower,~artificial flowers,~fake flower,~fake flowers,~dried flower,~dried flowers|λουλούδια,μπουκέτο,μπουκέτα
houseplant|GA||~plant,~plants,~house plant,~house plants,~houseplant,~houseplants,~indoor plant,~indoor plants,~artificial plant,~artificial plants,~fake plant,~fake plants|φυτό εσωτερικού χώρου,φυτά εσωτερικού χώρου
spade|GA||~spade,~spades,garden spade,garden spades,digging spade,digging spades|τσάπα,τσάπες
shovel|GA||~shovel,~shovels,garden shovel,garden shovels|φτυάρι,φτυάρια
snow_shovel|GA|shovel|snow shovel,snow shovels|φτυάρι χιονιού,φτυάρια χιονιού
garden_fork|GA||garden fork,garden forks,digging fork,digging forks|δίκρανο κήπου
candle_holder|FU||~candle holder,~candle holders,candlestick,candlesticks,tealight holder,tealight holders,tea light holder,tea light holders,candle lantern,candle lanterns|κηροπήγιο,κηροπήγια
bottle_opener|KI||bottle opener,bottle openers,corkscrew,corkscrews,tin opener,tin openers,can opener,can openers|ανοιχτήρι,ανοιχτήρια
safety_glasses|HT||safety glasses,safety goggles,safety spectacles,safety specs|προστατευτικά γυαλιά
ear_defenders|HT||ear defender,ear defenders,ear plug,ear plugs,earplug,earplugs|ωτοασπίδες
bath_bomb|BE||bath bomb,bath bombs,bath salts,bubble bath|άλατα μπάνιου
ride_on_car|BK|toy|ride on car,ride on cars,ride on toy,ride on toys,electric ride on,kids electric ride on,kids ride on,kids electric car,kids electric cars|αυτοκίνητο για παιδιά
"""


# Words that describe what the buyer wants from the product rather than what the
# product is. Each maps to the English word a feed uses for it, so a Greek preference
# can still filter an English feed. `None` means the word is understood but no feed
# text can confirm it (price and comfort are judgements, not attributes).
_QUALIFIER_TABLE = """
wireless|ασύρματο,ασύρματα,ασύρματος,ασύρματη,ασύρματες,ασύρματοι
kids|παιδικό,παιδικά,παιδικός,παιδική,παιδικές,για παιδιά
men|ανδρικό,ανδρικά,ανδρικός,ανδρική,αντρικό,αντρικά
women|γυναικείο,γυναικεία,γυναικείος,γυναικεία
electric|ηλεκτρικό,ηλεκτρικά,ηλεκτρικός,ηλεκτρική
cordless|μπαταρίας,επαναφορτιζόμενο,επαναφορτιζόμενο
inverter|inverter
portable|φορητό,φορητή,φορητός,φορητά
digital|ψηφιακό,ψηφιακή,ψηφιακός
gaming|gaming,παιχνιδιών
mechanical|μηχανικό,μηχανικό
ergonomic|εργονομική,εργονομικό,εργονομικός
quiet|αθόρυβο,αθόρυβη,αθόρυβος,ήσυχο
compact|μικρό,μικρή,μικρός
large|μεγάλο,μεγάλη,μεγάλος
black|μαύρο,μαύρη,μαύρος
white|λευκό,λευκή,άσπρο,άσπρη
leather|δερμάτινο,δερμάτινη,δερμάτινα
waterproof|αδιάβροχο,αδιάβροχη,αδιάβροχα
smart|έξυπνο,έξυπνη
petrol|βενζίνης,βενζινοκίνητο
upper arm|μπράτσου
wrist|καρπού
espresso|εσπρέσο
filter|φίλτρου
laser|λέιζερ
red|κόκκινο,κόκκινη,κόκκινος,κόκκινα
blue|μπλε
green|πράσινο,πράσινη,πράσινος,πράσινα
yellow|κίτρινο,κίτρινη,κίτρινος,κίτρινα
orange|πορτοκαλί
pink|ροζ
grey|γκρι
purple|μωβ
silver|ασημί,ασημένιο,ασημένια
gold|χρυσό,χρυσή,χρυσός,χρυσά
""".strip()

_JUDGEMENT_QUALIFIERS = (
    "φθηνό,φθηνή,φθηνός,φθηνά,φτηνό,φτηνή,φτηνός,οικονομικό,οικονομική,καλό,καλή,καλός,"
    "καλύτερο,καλύτερη,άνετο,άνετη,ποιοτικό,δυνατό,γρήγορο"
)


# English words that judge, or that shop, rather than say what is wanted: "best laptop",
# "cheap kettle", "air fryer deals uk". Understood and never a filter: no feed text can
# confirm a judgement, and price first already puts the cheapest first (the debugging,
# owner, 2026-11-07: "best" and "cheap" were read as words to match, «could not match:
# best»). Read only where they are not a product's name: "crop top" stays a name.
_ENGLISH_JUDGEMENT_WORDS = (
    "best,top,cheap,cheaper,cheapest,budget,affordable,inexpensive,good,great,quality,decent,"
    "reliable,recommended,popular,value,deal,deals,bargain,bargains,discount,discounted,sale,"
    "buy,online,uk,price,prices,review,reviews,rated,new,latest,nice,perfect,ideal,amazing"
)


@lru_cache(maxsize=1)
def get_english_judgement_words() -> tuple[str, ...]:
    return tuple(word.strip() for word in _ENGLISH_JUDGEMENT_WORDS.split(",") if word.strip())


# Words a buyer uses to ask for an item that is not new. PicWise shows refurbished and
# used products only when they are asked for (owner decision, 2026-10-10), so these
# words are read as a request about the item's condition and are never matched against
# feed text: the feed states a condition in its own column, in its own wording, which
# `picwise_providers.product_condition` reads. Written here, next to the other words
# that are not the product itself, so one file holds the query vocabulary.
_CONDITION_REQUEST_ENGLISH = (
    "refurbished,refurb,refurbs,reconditioned,renewed,used,second hand,secondhand,"
    "pre owned,preowned,open box,openbox,ex display,ex demo,refinished"
)
_CONDITION_REQUEST_GREEK = (
    "μεταχειρισμένο,μεταχειρισμένα,μεταχειρισμένος,μεταχειρισμένη,μεταχειρισμένες,"
    "μεταχειρισμένοι,μεταχειρισμένου,ανακατασκευασμένο,ανακατασκευασμένα,"
    "ανακατασκευασμένος,ανακατασκευασμένη,ανακαινισμένο,ανακαινισμένα,ανακαινισμένος,"
    "ανακαινισμένη,σεκοντ χαντ"
)


@dataclass(frozen=True)
class ConditionRequestWords:
    """The words that ask for a non-new item, in each language the buyer may type."""

    english: tuple[str, ...]
    greek: tuple[str, ...]


@lru_cache(maxsize=1)
def get_condition_request_words() -> ConditionRequestWords:
    def forms(table: str) -> tuple[str, ...]:
        return tuple(form.strip() for form in table.split(",") if form.strip())

    return ConditionRequestWords(
        english=forms(_CONDITION_REQUEST_ENGLISH),
        greek=forms(_CONDITION_REQUEST_GREEK),
    )


@dataclass(frozen=True)
class Qualifier:
    english: str | None
    greek: tuple[str, ...]


@lru_cache(maxsize=1)
def get_product_concepts() -> tuple[ProductConcept, ...]:
    concepts: list[ProductConcept] = []
    for line in _CONCEPT_TABLE.strip().splitlines():
        concept_id, mega, broader, english, greek = line.split("|")
        english_forms = tuple(form.strip() for form in english.split(",") if form.strip())
        greek_forms = tuple(form.strip() for form in greek.split(",") if form.strip())
        concepts.append(
            ProductConcept(
                concept_id=concept_id,
                mega_category_id=_MEGA[mega],
                english=tuple(form.lstrip("~") for form in english_forms),
                greek=tuple(form.lstrip("~") for form in greek_forms),
                broader=tuple(b for b in broader.split(",") if b),
                weak=tuple(
                    form[1:] for form in english_forms + greek_forms if form.startswith("~")
                ),
            )
        )
    return tuple(concepts)


@lru_cache(maxsize=1)
def get_product_concepts_by_id() -> dict[str, ProductConcept]:
    return {concept.concept_id: concept for concept in get_product_concepts()}


# Names of a kind that say which of its products are meant: a chandelier is a lamp, and a
# search for one is no search for every lamp. Absorbed into the kind's name they were lost, as
# the docstring above says a preference must never be: "wall light", "pendant light" and
# "chandelier" each answered with all 4,877 lamps, a £6 recessed light first, "armchair" with
# every chair, "step ladder" with every ladder, "torque wrench" (a kind of its own since) with every spanner (found on
# 2026-12-26 while the categories' pages were built; seen before, in `kind_choices._narrows`,
# for the choices of a general word alone). After each name, the words a product must carry to be
# one; none given, the name's own. A name that only says the kind in other words ("couch",
# "nightstand", "wrench") is not here, nor one most of its products do not say of themselves
# ("electric heater", "computer desk", "bed frame").
_NARROWER_NAMES_TABLE = """
clothes_airer | heated airer: heated; heated clothes airer: heated; heated clothes dryer: heated; rotary airer: rotary; rotary washing line: rotary
refrigerator | fridge freezer: freezer; wine cooler: wine
freezer | chest freezer: chest
fire_pit | chiminea
sauna | infrared sauna: infrared; outdoor sauna: outdoor
bird_feeder | bird table: table; bird house: house; bird bath: bath; nest box: nest
bakeware | baking tray: tray; cake tin: cake; muffin tin: muffin; loaf tin: loaf; roasting tin: roasting
tie | bow tie: bow; silk tie: silk
heater | electric fire: fire; electric fireplace: fireplace; fireplace; fireplace stove: stove; log burner: burner; wood burner: burner
water_heater | immersion heater: immersion
iron | steam generator iron: generator
coffee_machine | espresso machine: espresso
cooker | range cooker: range
hob | induction hob: induction
mixer | stand mixer: stand; hand mixer: hand; electric whisk: hand
food_processor | food chopper: chopper; mini chopper: chopper; multi chopper: chopper; electric chopper: chopper; vegetable chopper: chopper
cookware | saucepan; stock pot: stock; casserole dish: casserole; casserole pot: casserole; casserole set: casserole; casserole; cookware set: set
chair | armchair; recliner; accent chair: accent
bed | divan; divan bed: divan; divan base: divan; day bed: day; daybed
lamp | desk lamp: desk; ceiling light: ceiling; pendant light: pendant; wall light: wall; chandelier; downlight; spotlight; floodlight; flood light: floodlight; uplighter; wall lantern: lantern; picture light: picture; step light: step; cabinet light: cabinet; cupboard light: cupboard; security light: security; night light: night; track light: track; outdoor light: outdoor; garden light: outdoor; exterior light: outdoor; bathroom light: bathroom; kitchen light: kitchen; bedroom light: bedroom; living room light: living room; dining room light: dining room; hallway light: hallway; solar light: solar; led light: led; hanging light: hanging; light pendant: pendant; ceiling pendant: pendant; ceiling lighting: ceiling; wall lighting: wall; pendant lighting: pendant; outdoor lighting: outdoor; garden lighting: outdoor; bathroom lighting: bathroom; kitchen lighting: kitchen; bedroom lighting: bedroom; living room lighting: living room; dining room lighting: dining room; hallway lighting: hallway; led lighting: led; desk light: desk; bedside light: bedside; reading light: reading; flush light: flush; island light: island; spot light: spotlight; strip light: strip; hall light: hall; landing light: landing; porch light: porch; cupboard lighting: cupboard; cabinet lighting: cabinet; track lighting: track; post light: post; post lantern: post lantern; deck light: deck; ground light: ground; spike light: spike; stake light: stake; bollard light: bollard; bulkhead light: bulkhead; night light: night; shaver light: shaver; recessed light: recessed; recessed lighting: recessed; pendant lighting: pendant; ceiling lighting: ceiling; wall lighting: wall; mirror light: mirror; mirror lamp: mirror; lantern; outdoor lantern: outdoor lantern; garden lantern: outdoor lantern; solar lantern: solar lantern; led strip: strip; led strip light: strip
bench | dining bench: dining; storage bench: storage; shoe bench: shoe; shoe storage bench: shoe; hallway bench: hallway; entryway bench: entryway
stool | bar stool: bar; barstool: bar; breakfast bar stool: bar; kitchen bar stool: bar; breakfast bar chair: bar; counter stool: counter; kitchen stool: kitchen; breakfast stool: breakfast; dressing table stool: dressing; dressing stool: dressing; vanity stool: vanity; storage stool: storage
footstool | pouffe; pouf: pouffe; storage ottoman: storage; ottoman
chest_of_drawers | tallboy; tall boy: tallboy
light_bulb | led bulb: led; smart bulb: smart
smartphone | iphone; galaxy phone: galaxy; 5g phone: 5g; 5g mobile phone: 5g
mobile_phone | flip phone: flip; big button phone: button; senior phone: senior; feature phone: feature
keyboard | keyboard and mouse: mouse; keyboard mouse set: mouse; keyboard mouse combo: mouse; keyboard and mouse set: mouse; keyboard and mouse combo: mouse; mouse and keyboard: mouse; mouse and keyboard set: mouse
scanner | document scanner: document; barcode scanner: barcode; barcode reader: barcode; bar code reader: barcode; bar code scanner: barcode
desk_phone | conference phone: conference
phone_charger | wall charger: wall; usb charger: usb
charging_cable | lightning cable: lightning
smartwatch | fitness tracker: tracker; apple watch: apple; fitbit
desktop_pc | workstation
memory_card | micro sd card: microsd; microsd; micro sd: microsd; microsd card: microsd; compactflash card: compactflash
battery | rechargeable battery: rechargeable; alkaline battery: alkaline; aa battery: aa; aaa battery: aaa
pen | ballpoint pen: ballpoint; ballpoint; gel pen: gel; rollerball pen: rollerball; fountain pen: fountain
marker | permanent marker: permanent; whiteboard marker: whiteboard; highlighter
network_switch | gigabit switch: gigabit; poe switch: poe; managed switch: managed; unmanaged switch: unmanaged
storage_drive | external hard drive: external; ssd; solid state drive: ssd; hdd; hard disk: hdd; hard disk drive: hdd; external drive: external
docking_station | usb hub: hub
television | smart tv: smart
speaker | bluetooth speaker: bluetooth; portable speaker: portable
headphones | headset; earbud; airpod: airpods
camera | mirrorless camera: mirrorless; dslr
amplifier | av receiver: receiver
brake_pads | brake disc: disc
tyres | winter tyre: winter; winter tire: winter; snow tyre: winter; summer tyre: summer; summer tire: summer; all season tyre: all-season; all season tire: all-season; all weather tyre: all-season; 4 season tyre: all-season; four season tyre: all-season; run flat tyre: run-flat; runflat tyre: run-flat; run flat: run-flat; van tyre: van
child_car_seat | booster seat: booster
bicycle | city bike: city; mountain bike: mountain
drill | drill driver: driver; combi drill: combi; impact drill: impact; hammer drill: hammer; drill and impact driver: impact driver; drill and impact driver set: impact driver; drill and impact driver kit: impact driver; combi drill and impact driver: combi impact driver; combi drill and impact driver set: combi impact driver; combi drill and impact driver kit: combi impact driver; drill impact driver: impact driver; drill impact driver set: impact driver; drill driver and impact driver: impact driver; drill driver set: driver
rotary_hammer | sds drill: sds; demolition hammer: demolition
sander | orbital sander: orbital; belt sander: belt
strap_wrench | strap wrench: strap; chain wrench: chain
caravan_mattress | caravan mattress: caravan; static caravan mattress: caravan; campervan mattress: campervan; motorhome mattress: motorhome; boat mattress: boat; truck mattress: truck; lorry mattress: lorry
pipe_wrench | stillson; stillson wrench: stillson; stillson pipe wrench: stillson
cordless_ratchet | cordless ratchet: cordless; cordless ratchet wrench: cordless; air ratchet: air; air ratchet wrench: air
laser_level | cross line laser: cross; line laser level: line; rotary laser level: rotary; rotation laser level: rotation
hand_saw | pruning saw: pruning; hacksaw; hack saw: hacksaw
steam_mop | steam mop: mop
shoe_storage | shoe rack: rack
multi_tool | oscillating multi tool: oscillating
pliers | mole grip: locking; mole wrench: locking; vise grip: locking; locking plier: locking; crimping tool: crimping; crimping pliers: crimping; crimper: crimping
circular_saw | plunge saw: plunge; track saw: plunge
ladder | step ladder: step; telescopic ladder: telescopic
tap | mixer tap: mixer
paint | wall paint: wall; primer
smoke_detector | carbon monoxide detector: monoxide
massager | massage gun: gun
hair_clipper | beard trimmer: beard
cot | travel cot: travel
barbell | barbell set: set; curl bar: curl
weight_rack | weight plate rack: plate; dumbbell rack: dumbbell; kettlebell rack: kettlebell
weight_plates | olympic plate: olympic; bumper plate: bumper
trousers | chino; cargo trousers: cargo
jacket | coat; parka; anorak; windbreaker; windcheater: windbreaker; overcoat
top | long sleeve top: long sleeve; sleeveless top: sleeveless; gym top: gym; thermal top: thermal; knitted top: knitted
sweater | cardigan; sweater vest: vest; knitted vest: vest; polo neck: rollneck
underwear | boxer; brief; boxer short: boxer
swimwear | swimsuit; swim shorts: shorts; bikini
jumpsuit | playsuit; romper; romper suit: romper
wall_shelf | floating shelf: floating; picture ledge: picture
boots | ankle boot: ankle
sandals | slider; flip flop: flip
ring | gold ring: gold; silver ring: silver; engagement ring: engagement; eternity band: eternity; wedding band: wedding
necklace | pendant; gold chain; silver chain; neck chain: chain; mens chain: chain; curb chain: curb; belcher chain: belcher; figaro chain: figaro; snake chain: snake; cuban chain: cuban; tennis chain: tennis; choker
bracelet | bangle; anklet; ankle bracelet: anklet
blanket | fleece blanket: fleece; electric blanket: electric; heated blanket: heated; weighted blanket: weighted; heated throw: heated; throw; sofa throw: throw; bed throw: throw
cushion | scatter cushion: scatter; seat cushion: seat; garden cushion: garden
guitar | acoustic guitar: acoustic; electric guitar: electric; bass guitar: bass; classical guitar: classical; ukulele
hob | hot plate: hot; hotplate: hot
mug | travel mug: travel
flowers | dried flower: dried; artificial flower: artificial; fake flower: artificial
drinks | whisky; whiskey; vodka; gin; rum; tequila; brandy; cognac; bourbon; champagne; prosecco; beer; lager; cider; wine; red wine: red; white wine: white; rose wine: rose; sparkling wine: sparkling
hair_accessories | hair tie: tie; hair band: band; hairband; hair clip: clip; hair slide: slide; hair bow: bow; hair claw: claw; hair grip: grip; hair pin: pin; scrunchie; headband
musical_keyboard | digital piano: piano; electric piano: piano; piano; synthesiser; synthesizer
bin_bags | bin bag: bin; bin liner: bin; freezer bag: freezer; sandwich bag: sandwich; food bag: food; refuse sack: refuse
curtain_rail | curtain ring: ring; curtain pole: pole; curtain track: track; curtain rod: rod; curtain hook: hook
shower_enclosure | shower screen: screen; shower door: door; shower tray: tray
tape | duct tape: duct; gaffer tape: gaffer; masking tape: masking; parcel tape: parcel; packing tape: packing; electrical tape: electrical; double sided tape: double
tiles | wall tile: wall; floor tile: floor; bathroom tile: bathroom; kitchen tile: kitchen
bowl | mixing bowl: mixing; salad bowl: salad; cereal bowl: cereal; pasta bowl: pasta; fruit bowl: fruit; serving bowl: serving
basket | storage basket: storage; wicker basket: wicker; log basket: log
door | internal door: internal; interior door: internal; front door: front; composite door: composite; barn door: barn; patio door: patio; sliding door: sliding
bottle_opener | corkscrew; tin opener: tin; can opener: can
toilet_roll | kitchen roll: kitchen
toilet | toilet seat: seat
ear_defenders | ear plug: plug; earplug: plug
shoes | loafer
video_game | guitar hero
earrings | ear stud: stud; stud earring: stud; ear cuff: cuff; huggie hoop: huggie; hoop earring: hoop
laptop_bag | laptop sleeve: sleeve
handbag | shoulder bag: shoulder; crossbody bag: crossbody; tote bag: tote
wallet | purse
hat | cap; beanie; golf visor: visor; visor cap: visor; visor; snapback
tablet | ipad
e_reader | kindle
ram_memory | ddr3 ram: ddr3; ddr4 ram: ddr4; ddr5 ram: ddr5; laptop ram: sodimm; laptop memory: sodimm; sodimm ram: sodimm; sodimm; so dimm: sodimm; so dimm ram: sodimm
pc_cooling | case fan: fan; pc fan: fan; cpu cooler: cooler; liquid cooler: liquid
tv_box | tv stick: stick; streaming stick: stick
selfie_stick | tripod
car_audio | car speaker: speaker
knife_set | chef knife: chef
dinnerware | dinner plate: plate
grill | gas grill: gas; gas bbq: gas; charcoal grill: charcoal; charcoal bbq: charcoal
garden_furniture | garden chair: chair; garden table: table; garden bench: bench; outdoor chair: chair; outdoor table: table; outdoor bench: bench; outdoor sofa: sofa; outdoor corner sofa: corner sofa; garden dining table: dining table; outdoor dining table: dining table; garden dining chair: dining chair; outdoor dining chair: dining chair; garden coffee table: coffee; outdoor coffee table: coffee; garden side table: side; outdoor side table: side; garden storage bench: storage; outdoor storage bench: storage; garden table and chair: table-and-chairs; garden table and chair set: table-and-chairs; bistro table and chair: bistro; garden chaise lounge: chaise; garden chaise longue: chaise; outdoor chaise lounge: chaise; outdoor table and chair: table-and-chairs; patio table and chair: table-and-chairs; garden table set: table set; garden dining set: dining set; patio dining set: dining set; outdoor dining set: dining set; garden lounge set: lounge set; outdoor lounge set: lounge set; garden sofa set: sofa set; outdoor sofa set: sofa set; garden sofa: sofa; garden corner sofa: corner sofa; patio set: set; garden bistro set: bistro; bistro set: bistro; rattan garden set: rattan set; rattan furniture set: rattan set; sun lounger: lounger; sunlounger: lounger; garden lounger: lounger; rattan furniture: rattan
pool | paddling pool: paddling
flower_pot | planter; planter box: planter; planter bed: planter; raised garden bed: raised; raised bed: raised; raised flower bed: raised
greenhouse | polytunnel; cold frame: cold
towels | bath towel: bath; beach towel: beach
bed_linen | duvet cover: duvet; bed sheet: sheet; fitted sheet: fitted; flat sheet: flat
pillowcase | silk pillowcase: silk; satin pillowcase: satin; oxford pillowcase: oxford; housewife pillowcase: housewife
curtains | net curtain: net; voile curtain: voile; voile panel: voile; voile
window_blind | roller blind: roller; roman blind: roman; venetian blind: venetian; vertical blind: vertical; blackout blind: blackout; pleated blind: pleated; skylight blind: skylight; zebra blind: zebra; day and night blind: night; bamboo blind: bamboo; wooden blind: wooden; honeycomb blind: honeycomb
wall_clock | alarm clock: alarm
game_table | football table: football; table football: football; foosball table: foosball; pool table: pool; snooker table: snooker; air hockey table: hockey; table tennis table: tennis; ping pong table: pong; poker table: poker
makeup | foundation; mascara; lipstick
wheelchair | rollator; walking frame: walking
table | dining set: dining-set; dining table set: dining-set; dining room set: dining-set; vanity desk: dressing; vanity table: dressing; makeup table: dressing; make up table: dressing; makeup desk: dressing; make up desk: dressing
perfume | aftershave: men; after shave: men
exercise_bike | spin bike: spin; spinning bike: spin
laptop | macbook; mac book: macbook; chromebook
propagator | heated propagator: heated
golf_bag | golf stand bag: stand; stand bag: stand; golf cart bag: cart; cart bag: cart; golf trolley bag: cart; golf carry bag: carry
golf_travel_cover | golf bag rain cover: rain; golf rain cover: rain
golf_trolley | push trolley: push; golf push trolley: push; golf pull trolley: push; golf push cart: push; golf electric trolley: electric
golf_wedge | sand wedge: sand; lob wedge: lob; gap wedge: gap; pitching wedge: pitching
golf_grip | putter grip: putter
golf_headcover | driver headcover: driver; putter headcover: putter; putter cover: putter
golf_rangefinder | golf laser: laser; golf gps: gps
golf_launch_monitor | golf simulator: simulator
clamp | screw clamp: screw; bar clamp: bar; sash clamp: sash; spring clamp: spring; quick clamp: quick; trigger clamp: trigger; toggle clamp: toggle
bench_vice | drill press vice: drill
pin_punch | punch set: set; pin punch set: set; centre punch: centre; center punch: centre; hollow punch set: hollow; number punch set: number; letter punch set: letter
wire_cutters | side cutter: side; cable cutter: cable; diagonal cutter: diagonal; cable cropper: cable; cable shear: cable
hand_plane | block plane: block; smoothing plane: smoothing; rebate plane: rebate; jointer plane: jointer; jack plane: jack
paddle_mixer | cement mixer: cement; concrete mixer: concrete; plaster mixer: plaster; mortar mixer: mortar
torch | led torch: led; pen torch: pen; rechargeable torch: rechargeable; pocket torch: pocket
work_light | inspection light: inspection; inspection lamp: inspection
safe | gun safe: gun; gun cabinet: gun; underfloor safe: underfloor; floor safe: floor; wall safe: wall; deposit safe: deposit; hotel safe: hotel; laptop safe: laptop; charging safe: charging; battery safe: battery; vehicle safe: vehicle
glassware | wine glass: wine; beer glass: beer; pint glass: pint; whisky glass: whisky; whiskey glass: whisky; gin glass: gin; shot glass: shot; champagne flute: champagne; champagne glass: champagne; cocktail glass: cocktail; highball glass: highball; tankard
hammer | mallet; rubber mallet: mallet; sledge hammer: sledge; sledgehammer: sledge; claw hammer: claw; club hammer: club
garden_shed | bike shed: bike; metal shed: metal
multimeter | clamp meter: clamp
tile_cutter | tile saw: saw
fan | pedestal fan: pedestal; floor fan: floor
ceiling_fan | ceiling fan light: light; ceiling fan with light: light; ceiling light fan: light; fan light: light; fan with light: light
extractor_fan | bathroom fan: bathroom; shower fan: shower; bathroom extractor: bathroom
ventilation_fan | exhaust fan: exhaust; acoustic fan: acoustic; silenced fan: silenced; duct fan: duct; ducted fan: duct; inline fan: inline; in line fan: inline; axial fan: axial; plate fan: plate; roof fan: roof; centrifugal fan: centrifugal; mixed flow fan: mixed flow
tv_stand | tv corner stand: corner; corner tv stand: corner; corner tv unit: corner
storage_cabinet | drinks cabinet: drinks; cocktail cabinet: cocktail; bar cabinet: bar; home bar cabinet: bar; wine cabinet: wine
mattress_topper | foam topper: foam; memory foam topper: memory foam
pin_badge | enamel pin: enamel
lathe | wood lathe: wood
chisel | bolster chisel: bolster; brick bolster: bolster
water_filter | under sink water filter: sink; countertop water filter: countertop; gravity water filter: gravity
gazebo | party tent: tent
heat_recovery_unit | single room heat recovery unit: single room
ventilation_unit | mev unit: mev
monitor_arm | monitor stand: stand; monitor riser: riser
radiator | vertical radiator: vertical; towel radiator: towel; oil filled radiator: oil
card_game | playing card: playing
body_lotion | hand cream: hand
face_cream | day cream: day; night cream: night
dice_tray | dice tower: tower; dice tray: tray; dice bag: bag; dice box: box; dice vault: vault
joint_support | knee support: knee; knee brace: knee; knee sleeve: knee; elbow support: elbow; elbow brace: elbow; elbow sleeve: elbow; ankle support: ankle; ankle brace: ankle; wrist support: wrist; wrist brace: wrist; back brace: back
sofa_cover | armchair cover: armchair; chair cover: chair; dining chair cover: dining chair
string_lights | christmas tree light: christmas tree; christmas light: christmas; xmas light: christmas; xmas tree light: christmas tree; festoon light: festoon; icicle light: icicle; cluster light: cluster; curtain light: curtain; rope light: rope; net light: net
body_jewellery | belly bar: belly; belly ring: belly; belly button bar: belly; belly button ring: belly; navel bar: belly; navel ring: belly; nose stud: nose stud; nose ring: nose; nose pin: nose; nose bone: nose bone; nose screw: nose screw; nose hoop: nose; septum ring: septum; septum clicker: septum; labret; labret stud: labret; tongue bar: tongue; tongue stud: tongue; tragus stud: tragus; tragus earring: tragus; cartilage earring: cartilage; cartilage stud: cartilage; helix earring: helix; daith ring: daith; segment ring: segment; ear stretcher: stretcher
jewellery_set | necklace and earring set: necklace earring; necklace and earrings set: necklace earring; necklace earring set: necklace earring; earring and necklace set: necklace earring; necklace and bracelet set: necklace bracelet; bracelet and necklace set: necklace bracelet; necklace and ring set: necklace ring; necklace ring set: necklace ring
bodysuit | unitard; leotard
blazer | tuxedo jacket: tuxedo; dinner jacket: dinner
suit | tuxedo
hat | hat and scarf: scarf; hats and scarves: scarf; hat and scarf set: scarf; hat and scarf sets: scarf; beanie and scarf: beanie scarf; beanie and scarf set: beanie scarf; beanie hat and scarf: beanie scarf; hat scarf: scarf; hat scarf set: scarf; beanie scarf: beanie scarf; beanie scarf set: beanie scarf; beanie hat scarf: beanie scarf
overshirt | shacket: shacket
playset | climbing frame: climbing; climbing frames: climbing; kids slide: slide; childrens slide: slide; toddler slide: slide; garden slide: slide; kids swing: swing; toddler swing: swing; childrens swing: swing
console_case | switch2 case: switch 2; steam deck case: steam deck
soft_toy | teddy bear: teddy; teddy; baby comforter: comforter
game_controller | dualsense: dualsense; dualsense controller: dualsense; dualshock: dualshock; dualshock controller: dualshock; joy con: joy; joycon: joy; fight stick: stick; fighting stick: stick; arcade stick: stick; split pad: split
smart_lock | keyless door lock: keyless
door_lock | mortice lock: mortice; rim lock: rim; euro cylinder: cylinder; cylinder lock: cylinder; night latch: nightlatch; nightlatch: nightlatch
padlock | combination padlock: combination
tool_bag | tool backpack: backpack; tool belt: belt
bathroom_cabinet | bathroom mirror cabinet: mirror; mirror cabinet: mirror; mirrored bathroom cabinet: mirror; vanity unit: vanity; bathroom vanity unit: vanity
kitchen_unit | kitchen wall unit: wall; kitchen base unit: base
sack_truck | platform trolley: platform
steel_rule | folding rule: folding; steel rule: steel; steel ruler: steel
sharpener | knife sharpener: knife; sharpening stone: stone; whetstone: stone; sharpening steel: steel
tap_and_die | tap and die set: tap die set; tap die set: tap die set; tap and die: tap die; thread tap set: tap set; tap and split die set: tap die set
pry_bar | pry bar set: set
paint_brush | paint brush set: set
paint_roller | paint roller set: set
allen_keys | allen key set: set; hex key set: set
dice | dice set: set
gear_puller | puller set: set
stud_finder | cable detector: cable; cable sensor: cable; pipe detector: pipe
"""


def _name_key(name: str) -> str:
    """A name in the singular, each word of it: "ceiling lights" and "ceiling light" alike."""
    words = []
    for word in name.lower().split():
        if word in {"christmas", "xmas"}:
            pass
        elif len(word) > 4 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif word.endswith(("sses", "ches", "shes", "xes")):
            word = word[:-2]
        elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        words.append(word)
    return " ".join(words)


@lru_cache(maxsize=1)
def _narrower_names() -> dict[str, dict[str, tuple[str, ...]]]:
    table: dict[str, dict[str, tuple[str, ...]]] = {}
    for line in _NARROWER_NAMES_TABLE.strip().splitlines():
        concept_id, _, names = line.partition("|")
        held = table.setdefault(concept_id.strip(), {})
        for item in names.split(";"):
            name, _, words = item.partition(":")
            held[_name_key(name)] = tuple((words or name).split())
    return table


def narrower_name_words(concept_id: str, name: str) -> tuple[str, ...]:
    """The words a product of the kind must carry when a search names it by `name`:
    ("pendant",) for "pendant lights"; () for a name that says the whole kind. A name a letter
    or two off, as a search may type it, is read as the nearest of the kind's names."""
    names = _narrower_names().get(concept_id)
    if not names:
        return ()
    key = _name_key(name)
    if key in names:
        return names[key]
    concept = get_product_concepts_by_id().get(concept_id)
    every = {_name_key(known) for known in (concept.english if concept else ())} | set(names)
    if key in every:
        return ()
    nearest = get_close_matches(key, sorted(every), n=1, cutoff=0.75)
    return names.get(nearest[0], ()) if nearest else ()


def broader_concepts(concept_id: str) -> tuple[str, ...]:
    """The concept itself followed by every concept it is a kind of."""
    by_id = get_product_concepts_by_id()
    ordered: list[str] = []
    pending = [concept_id]
    while pending:
        current = pending.pop(0)
        if current in ordered or current not in by_id:
            continue
        ordered.append(current)
        pending.extend(by_id[current].broader)
    return tuple(ordered)


@lru_cache(maxsize=1)
def get_qualifiers() -> tuple[Qualifier, ...]:
    qualifiers = [
        Qualifier(
            english=english.strip(),
            greek=tuple(form.strip() for form in greek.split(",") if form.strip()),
        )
        for english, greek in (line.split("|") for line in _QUALIFIER_TABLE.splitlines())
    ]
    qualifiers.append(
        Qualifier(
            english=None,
            greek=tuple(form.strip() for form in _JUDGEMENT_QUALIFIERS.split(",") if form.strip()),
        )
    )
    return tuple(qualifiers)


@lru_cache(maxsize=32)
def spec_fields_for_mega_category(mega_category_id: str) -> tuple[str, ...]:
    """The product rules' spec fields for a mega category, read from the deep packs."""
    import importlib

    for name in (
        "home_living_appliances",
        "tech_electronics_office",
        "auto_moto_mobility",
        "tools_diy_garden_repair",
        "health_beauty_family_lifestyle",
        "fashion_footwear_jewelry_accessories",
    ):
        try:
            module = importlib.import_module(f"picwise_taxonomy.deep_packs.{name}")
            pack = getattr(module, f"get_{name}_pack")()
        except (ImportError, AttributeError):
            continue
        for record in pack.get("mega_categories", []):
            if record.get("mega_category_id") == mega_category_id:
                return tuple(record.get("spec_fields") or ())
    return tuple()
