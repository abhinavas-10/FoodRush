"""Fictional FoodRush menus. Photos are illustrative, not restaurant listings."""

# Restaurant photo, neighbourhood, delivery minutes, and three menu chapters.
# Each dish row contains a name, INR price, diet (V = vegetarian, P = plant-based,
# N = non-vegetarian), and a short description. No allergen or nutrition claims.
CATALOG = [
    ("Mango Tree Kitchen", "mango-tree-kitchen", "Indian", "Indiranagar", 25, "1603894584373-5ac82b2ae398", (
        ("From the tandoor", """
Paneer tikka|219|V|Yogurt-marinated paneer with peppers and mint chutney
Chicken tikka|259|N|Charred boneless chicken with lemon and onion
Tandoori mushroom|199|V|Button mushrooms with a spiced yogurt crust
Aloo chaat|129|V|Crisp potatoes, tamarind and masala
"""), ("Curries and bowls", """
Butter chicken|329|N|Roasted chicken in tomato and butter gravy
Palak paneer|279|V|Soft paneer simmered with spinach and garlic
Chana masala|209|P|Chickpeas, ginger and roasted cumin
Dal tadka|189|P|Yellow lentils finished with cumin and chilli oil
"""), ("On the side", """
Jeera rice|109|P|Basmati tossed with toasted cumin
Garlic naan|79|V|Tandoor bread brushed with garlic butter
Cucumber raita|69|V|Whisked yogurt with cucumber and cumin
Mango lassi|119|V|Chilled yogurt blended with ripe mango
"""))),
    ("Pepper Coast Kitchen", "pepper-coast-kitchen", "Kerala", "Domlur", 32, "1603894584373-5ac82b2ae398", (
        ("Breakfast and snacks", """
Appam pair|89|P|Two soft-centred rice hoppers with crisp edges
Puttu and kadala|159|P|Steamed rice and coconut with black chickpea curry
Banana fritters|99|P|Ripe plantain in a crisp batter
Egg roast|149|N|Boiled eggs with slow-cooked onion and pepper
"""), ("Coastal mains", """
Kerala fish curry|329|N|Fish simmered with tamarind and red chilli
Chicken pepper roast|299|N|Chicken with shallots, curry leaves and cracked pepper
Avial|209|V|Mixed vegetables with coconut and yogurt
Vegetable stew|199|P|Potatoes and beans simmered in coconut milk
"""), ("Rice and sweets", """
Matta rice|99|P|Steamed Kerala red rice
Malabar parotta|59|P|Flaky layered flatbread
Coconut thoran|109|P|Cabbage tossed with grated coconut and mustard seed
Palada payasam|139|V|Slow-cooked rice flakes and sweet milk
"""))),
    ("Lantern Wok", "lantern-wok", "Chinese", "Koramangala", 29, "1563245372-f21724e3856d", (
        ("Small plates", """
Vegetable wontons|149|P|Crisp wrappers with cabbage, carrot and ginger
Chicken dumplings|199|N|Steamed dumplings with chicken and scallion
Chilli cottage cheese|209|V|Crisp paneer tossed with peppers and soy
Sesame cucumber|109|P|Chilled cucumber with sesame and rice vinegar
"""), ("Hot from the wok", """
Kung pao chicken|289|N|Chicken, peanuts and dried chillies in a glossy sauce
Garlic tofu|249|P|Tofu and greens in a fragrant garlic sauce
Black pepper mushrooms|259|P|Mushrooms and onions tossed with cracked pepper
Ginger fish|319|N|Fish fillets with ginger and spring onions
"""), ("Rice and noodles", """
Vegetable fried rice|179|P|Wok-fried rice with beans and carrot
Egg fried rice|199|N|Rice tossed with egg and scallion
Hakka noodles|209|P|Wok-tossed wheat noodles and crisp vegetables
Chicken chilli noodles|249|N|Chicken and noodles with roasted chilli
"""))),
    ("Little Napoli", "little-napoli", "Italian", "Koramangala", 32, "1579751626657-72bc17010498", (
        ("Antipasti", """
Tomato bruschetta|149|P|Grilled sourdough with tomato, basil and olive oil
Roasted potato wedges|139|P|Rosemary potatoes with sea salt
Caprese salad|229|V|Tomato, basil and vegetarian mozzarella
Mushroom crostini|179|V|Garlic mushrooms over toasted bread and ricotta
"""), ("From the oven", """
Margherita pizza|329|V|Tomato, vegetarian mozzarella and fresh basil
Garden pizza|369|V|Roasted peppers, olives and vegetarian mozzarella
Chicken pesto pizza|419|N|Roast chicken, basil pesto and cheese
Garlic flatbread|149|P|Olive oil, garlic and rosemary on hand-stretched dough
"""), ("Pasta and sweets", """
Penne arrabbiata|249|P|Penne in a spicy tomato and garlic sauce
Mushroom linguine|319|V|Linguine with roasted mushrooms and vegetarian hard cheese
Chicken ragu pasta|359|N|Rigatoni with a slow-cooked chicken and tomato sauce
Chocolate panna cotta|159|V|Chocolate cream set with agar and served chilled
"""))),
    ("Bun & Beyond", "bun-and-beyond", "Burgers", "Indiranagar", 22, "1568901346375-23c9450c58cd", (
        ("Signature burgers", """
Classic smash burger|319|N|Double patty, cheddar, pickles and house sauce
Crispy garden burger|269|V|Chickpea patty, slaw and green chutney
Spiced chicken burger|299|N|Crisp chicken thigh and tamarind slaw
Mushroom melt|289|V|Grilled mushrooms with cheddar and onion jam
"""), ("Sides", """
Sea salt fries|109|P|Skin-on potato fries with sea salt
Paprika wedges|129|P|Chunky potato wedges with smoked paprika
Crunchy slaw|99|V|Cabbage and carrots in a yogurt dressing
Cheddar fries|179|V|Golden fries with warm vegetarian cheddar sauce
"""), ("Drinks and sweets", """
Lime soda|79|P|Fresh lime and sparkling water
Cold brew|119|P|Slow-steeped coffee over ice
Chocolate shake|159|V|Milk, cocoa and vanilla ice cream
Salted caramel sundae|169|V|Vanilla ice cream with salted caramel
"""))),
    ("Sora Sushi Bar", "sora-sushi-bar", "Japanese", "Whitefield", 38, "1579871494447-9811cf80d66c", (
        ("Maki and small plates", """
Avocado maki|249|P|Six avocado rolls with toasted sesame
Cucumber maki|199|P|Six crisp cucumber rolls with nori
Salmon maki|329|N|Six salmon and sushi-rice rolls
Salted edamame|139|P|Steamed edamame with sea salt
"""), ("Rice bowls", """
Salmon poke bowl|449|N|Salmon, sushi rice, cucumber and edamame
Teriyaki chicken bowl|339|N|Glazed chicken, rice and greens
Sesame tofu bowl|289|P|Seared tofu with sesame rice and pickled carrots
Mushroom donburi|279|P|Soy-glazed mushrooms over steamed rice
"""), ("Noodles and sides", """
Ginger soba|239|P|Buckwheat noodles with ginger and scallion
Chicken udon|299|N|Thick noodles in a light chicken broth
Cabbage sesame salad|119|P|Shredded cabbage with toasted sesame dressing
Miso soup|99|P|Miso with kombu stock, tofu and wakame
"""))),
    ("The Dosa Room", "the-dosa-room", "South Indian", "Jayanagar", 20, "1668236543090-82eba5ee5976", (
        ("Dosas", """
Masala dosa|189|P|Golden rice crepe with turmeric potatoes and chutneys
Onion dosa|169|P|Crisp dosa topped with chopped onion
Ghee roast dosa|219|V|Extra-crisp dosa cooked with ghee
Podi dosa|179|P|Dosa dusted with toasted lentil spice powder
"""), ("Steamed and fried", """
Ghee podi idli|159|V|Soft idli with house podi and warm ghee
Idli and sambar|119|P|Steamed rice cakes with lentil and vegetable stew
Medu vada|109|P|Crisp lentil fritters with coconut chutney
Vegetable uttapam|169|P|Thick rice pancake with tomato and carrot
"""), ("Rice and drinks", """
Lemon rice|149|P|Rice with lemon, turmeric and curry leaves
Curd rice|139|V|Soft rice with yogurt and mustard tempering
Ven pongal|159|V|Rice and moong dal with ghee and pepper
Filter coffee|79|V|Chicory coffee with hot frothed milk
"""))),
    ("Greenhouse Salads", "greenhouse-salads", "Healthy", "HSR Layout", 27, "1512621776951-a57141f2eefd", (
        ("Seasonal salads", """
Avocado crunch salad|329|P|Greens, avocado, toasted seeds and citrus dressing
Beet and feta salad|269|V|Roasted beetroot with vegetarian feta and greens
Herbed chickpea salad|239|P|Chickpeas, tomatoes, mint and cucumber
Grilled chicken salad|329|N|Grilled chicken, crisp greens and lemon vinaigrette
"""), ("Grain bowls", """
Harvest grain bowl|299|P|Quinoa, roasted vegetables and lemon tahini
Lemon tofu bowl|279|P|Seared tofu, brown rice and pickled onions
Smoky lentil bowl|259|P|Lentils, paprika squash and coriander
Yogurt chicken bowl|319|N|Grilled chicken with barley and yogurt herb dressing
"""), ("Light bites", """
Hummus and vegetables|149|P|Chickpea hummus with cucumber and carrots
Tomato soup|139|P|Roast tomatoes and basil blended smooth
Apple yogurt cup|139|V|Plain yogurt with spiced apple and oats
Ginger lemonade|99|P|Fresh lemon and ginger, served cold
"""))),
    ("Mesa Lime", "mesa-lime", "Mexican", "BTM Layout", 30, "1551504734-5ee1c4a1479b", (
        ("Tacos", """
Black bean tacos|219|P|Corn tortillas with black beans, salsa and lime
Grilled chicken tacos|279|N|Charred chicken with pico de gallo
Mushroom tacos|249|P|Chipotle mushrooms and crunchy cabbage
Paneer tacos|259|V|Grilled paneer and roasted pepper salsa
"""), ("Bowls and wraps", """
Veg burrito bowl|279|P|Rice, beans, corn and tomato salsa
Chicken burrito|319|N|Flour tortilla with chicken, rice and beans
Sweet potato bowl|259|P|Roasted sweet potato with beans and lime rice
Cheese quesadilla|239|V|Toasted tortilla with vegetarian cheddar and peppers
"""), ("Extras", """
Guacamole and chips|169|P|Smashed avocado and crisp corn chips
Roasted corn cup|109|P|Roasted corn with lime and chilli
Tomato salsa|59|P|Tomatoes, onion, coriander and green chilli
Cinnamon churros|139|V|Warm cinnamon-dusted dough with chocolate sauce
"""))),
    ("Ember & Tandoor", "ember-and-tandoor", "North Indian", "Ulsoor", 33, "1603894584373-5ac82b2ae398", (
        ("Street bites", """
Amritsari fish|289|N|Crisp gram-flour fish with carom seed and lemon
Punjabi samosas|119|P|Two crisp pastries with spiced potato and peas
Dahi papdi chaat|149|V|Crackers with yogurt, tamarind and chickpeas
Tandoori cauliflower|179|P|Charred cauliflower with cumin and lime
"""), ("Punjabi mains", """
Sarson ka saag|249|V|Mustard greens slow-cooked and finished with ghee
Rajma masala|219|P|Kidney beans simmered with ginger and tomato
Kadai paneer|289|V|Paneer and peppers with fresh ground coriander
Punjabi chicken curry|329|N|Chicken in a home-style onion and tomato gravy
"""), ("Breads and sweets", """
Makki roti|79|P|Stone-ground corn flatbread cooked on the griddle
Amritsari kulcha|119|V|Tandoor bread filled with spiced potato
Phirni|139|V|Chilled ground-rice pudding scented with cardamom
Sweet saffron lassi|129|V|Whisked yogurt with saffron and a touch of sugar
"""))),
]

# The remaining dishes use original course illustrations.
DISH_PHOTOS = {
    "Classic smash burger": "1568901346375-23c9450c58cd",
    "Masala dosa": "1668236543090-82eba5ee5976",
    "Margherita pizza": "1579751626657-72bc17010498",
}
