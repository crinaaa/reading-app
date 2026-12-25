"""More hand-written questions about the story, in a short format.

One question per line:   level | question | right | wrong | wrong | wrong | why (optional)
level is easy, medium or hard; a * after it means the question gives away part
of the plot. To add a book, copy a block and change it, then raise VERSION in
generate.py so books that already have questions get the new ones too.
"""

from .popular_questions import STORIES as POPULAR

STORIES = {
("Pride and Prejudice", "Jane Austen"): """
easy | Which Bennet sister is the heroine? | Elizabeth | Jane | Mary | Kitty
easy | What does Mrs Bennet want most for her daughters? | To see them married | To send them to university | To move to London | To make them musicians
medium | Where does Mr Darcy first offend Elizabeth? | At a ball | In church | At a wedding | On a walk | He says she is "tolerable", and she hears him.
medium | Why does Jane have to stay at Netherfield? | She falls ill | Her carriage breaks | She is lost | She is asked to teach | She rode there in the rain, as her mother had planned.
hard | Who is Mr Collins's patroness? | Lady Catherine de Bourgh | Lady Lucas | Mrs Gardiner | Miss Bingley
""",
("Frankenstein", "Mary Shelley"): """
easy | What does Victor do when his creature first wakes? | He runs away | He gives it a name | He calls the police | He teaches it to speak
easy | Where is Robert Walton trying to sail? | The North Pole | India | The South Seas | America
medium | How does the creature learn to speak? | By secretly watching a family | From Victor | At a school | From a priest | He hides beside the De Lacey family's cottage.
medium | What does the creature ask Victor to make for him? | A companion | A house | A new face | A ship
medium | In which city did Victor grow up? | Geneva | Paris | Vienna | London
hard | Which poem does the creature find and read? | Paradise Lost | The Divine Comedy | The Odyssey | Beowulf
""",
("Nineteen Eighty-Four", "George Orwell"): """
easy | What does Winston secretly buy and write in? | A diary | A dictionary | A Bible | A newspaper
easy | What watches people inside their homes? | Telescreens | Robots | Drones | Guard dogs
medium | What does the note that Julia gives Winston say? | I love you | Run away | They are watching | Meet me at noon
medium | What is Winston's job? | Changing old newspaper articles | Teaching children | Building telescreens | Guarding prisoners
hard | Which of these is one of the Party's three slogans? | War is Peace | Work is Joy | Order is Truth | Silence is Safety | The others are "Freedom is Slavery" and "Ignorance is Strength".
""",
("The Hobbit", "J. R. R. Tolkien"): """
easy | Who leads the group of dwarves? | Thorin | Balin | Bombur | Gimli
easy | What does the ring that Bilbo finds do? | It makes him invisible | It lets him fly | It turns things to gold | It heals him
medium | What do Gandalf and the dwarves hire Bilbo as? | A burglar | A cook | A guide | A singer
medium | What happens to the three trolls? | They turn to stone in daylight | They drown | They run away | They join the dwarves
hard | What does Bilbo name his small sword? | Sting | Glamdring | Orcrist | Needle
""",
("Animal Farm", "George Orwell"): """
easy | What was the farm called before the animals took over? | Manor Farm | Foxwood | Pinchfield | Willow Farm
easy | Who owned the farm at the start? | Mr Jones | Mr Pilkington | Mr Frederick | Mr Whymper
easy | What do the sheep keep repeating? | Four legs good, two legs bad | All for one | Work and rest | Long live the farm
medium | Which old pig's dream starts the rebellion? | Old Major | Squealer | Napoleon | Snowball
medium | What does Boxer say whenever things go wrong? | I will work harder | It will be fine | Ask the pigs | We must leave
medium | What large project do the animals build? | A windmill | A bridge | A school | A tower
medium | Which pig is best at persuading the others? | Squealer | Napoleon | Old Major | Minimus
hard | What is the name of the song the animals sing? | Beasts of England | The Green Flag | Song of the Fields | Farmyard Morning
""",
("Atomic Habits", "James Clear"): """
easy | According to the book, what do you fall to the level of? | Your systems | Your goals | Your friends | Your luck | "You do not rise to the level of your goals."
medium | How do you break a bad habit, using the first law in reverse? | Make it invisible | Make it cheaper | Make it louder | Make it shorter
hard | What should you never do twice, according to the book? | Miss a habit | Change your goal | Ask for help | Write a list | Missing once is an accident; missing twice starts a new habit.
""",
("Harry Potter and the Philosopher's Stone", "J. K. Rowling"): """
easy | Where does Harry sleep at the Dursleys' house at the start? | In a cupboard under the stairs | In the attic | In the garage | On the sofa
easy | Which position does Harry play in Quidditch? | Seeker | Keeper | Beater | Chaser
medium | What creature gets into the school at Halloween? | A troll | A dragon | A giant spider | A werewolf
medium | What does the Mirror of Erised show? | Your deepest desire | Your future | Your enemies | Your past | "Erised" is "desire" backwards.
hard | What is Fluffy guarding? | A trapdoor | A treasure chest | The school gate | The library
""",
("A Man Called Ove", "Fredrik Backman"): """
easy | How old is Ove? | 59 | 49 | 69 | 79
medium | What makes the new neighbours meet Ove? | They back their trailer into his house | They lose their cat | They ask for sugar | They play loud music
hard | Why did the army refuse Ove when he was young? | A heart problem | Poor eyesight | A bad knee | He was too short
hard* | Whom do the neighbours stop the council from taking away? | Rune | Jimmy | Adrian | Patrick
""",
("Pet Sematary", "Stephen King"): """
easy | What makes the road by the house so dangerous? | Speeding trucks | Wild animals | Ice all year | Falling trees
easy | Which city does the family move from? | Chicago | New York | Boston | Detroit
medium | Why is Rachel so afraid of talking about death? | Her sister Zelda's death | Her father's illness | A plane crash | A nightmare
hard | What makes Louis think his dream about Pascow was real? | Mud and pine needles on his feet | A letter on the table | An open window | A broken clock
""",
("Where the Crawdads Sing", "Delia Owens"): """
easy | Who leaves the family first? | Kya's mother | Kya's father | Jodie | Kya
medium | What do Kya and Tate first leave for each other on a tree stump? | Feathers | Letters | Coins | Flowers
medium | Next to what is the body found? | An old fire tower | A lighthouse | A church | A bridge
hard | What does Tom Milton do for Kya? | He volunteers to be her lawyer | He publishes her books | He teaches her to read | He buys her boat
""",
("Twilight", "Stephenie Meyer"): """
easy | What are the Cullens? | Vampires | Werewolves | Witches | Ghosts
easy | In which class does Bella first sit next to Edward? | Biology | English | Maths | Art
medium | What does Edward save Bella from in the car park? | A sliding van | A falling tree | A fight | A fire
medium | What do the Cullens drink instead of human blood? | Animal blood | Red wine | Sea water | Nothing at all
medium | What happens to Edward's skin in sunlight? | It sparkles | It burns | It turns grey | It disappears
medium | What is Dr Cullen's first name? | Carlisle | Charlie | Billy | Jasper
hard | Which sport does Bella's stepfather, Phil, play? | Baseball | Football | Golf | Ice hockey
""",
("The Silent Patient", "Alex Michaelides"): """
easy | In which city is the story set? | London | New York | Paris | Dublin
medium | What does Alicia give Theo to read? | Her diary | A letter | A newspaper | A poem
hard | What is the job of Theo's wife, Kathy? | Actress | Nurse | Painter | Journalist
hard* | Who tied Alicia up on the night of the murder? | Theo | Max | Christian | Jean-Felix
""",
("The Little Prince", "Antoine de Saint-Exupéry"): """
easy | Where does the pilot meet the little prince? | In the desert | On an island | In a forest | In Paris
easy | What does the little prince first ask the pilot to draw? | A sheep | A rose | A fox | A star
easy | Which flower does the little prince love? | A rose | A tulip | A daisy | A sunflower
easy | Which animal asks the little prince to tame it? | A fox | A snake | A sheep | An elephant
medium | What does the pilot's childhood drawing, which adults call a hat, really show? | A snake that has eaten an elephant | A mountain | A sleeping bear | A volcano
medium | Which trees could destroy the little prince's planet? | Baobabs | Oaks | Pines | Palms
medium | What does the businessman do all day? | Counts the stars | Writes letters | Sells water | Paints maps
medium | Why does the lamplighter never rest? | His planet turns once a minute | He is afraid of the dark | The king orders it | He is looking for a star
hard | What is the little prince's planet called? | Asteroid B-612 | Asteroid 325 | Planet Zero | Asteroid X-100 | Asteroid 325 is the king's.
hard | How many volcanoes does the little prince have? | Three | One | Five | Seven | Two are active and one is extinct.
hard* | Which creature offers to send the little prince home? | A snake | A fox | A bird | A sheep
""",
("The Great Gatsby", "F. Scott Fitzgerald"): """
easy | Who tells the story? | Nick Carraway | Jay Gatsby | Tom Buchanan | Daisy Buchanan
easy | What is Gatsby famous for among his neighbours? | His huge parties | His garden | His racing cars | His paintings
easy | Whom is Gatsby in love with? | Daisy | Jordan | Myrtle | Catherine
medium | What colour is the light Gatsby looks at across the water? | Green | Red | Blue | White
medium | What is Jordan Baker known for? | Playing golf | Singing | Acting | Flying planes
medium | Where does Nick live? | West Egg | East Egg | The Valley of Ashes | Manhattan
medium | What is George Wilson's business? | A garage | A bakery | A bank | A hotel
hard | Whose eyes look out from an old billboard? | Doctor T. J. Eckleburg | Meyer Wolfshiem | Dan Cody | George Wilson
hard | What was Gatsby's name when he was born? | James Gatz | John Gates | Jack Cody | Jacob Gant
hard | Which university did Nick go to? | Yale | Harvard | Oxford | Princeton | Gatsby is the one who talks about Oxford.
hard* | Who was driving the car that killed Myrtle? | Daisy | Gatsby | Tom | Nick
""",
("To Kill a Mockingbird", "Harper Lee"): """
easy | Who tells the story? | Scout | Jem | Dill | Atticus
easy | What is Atticus's job? | Lawyer | Doctor | Teacher | Sheriff
easy | Which mysterious neighbour fascinates the children? | Boo Radley | Bob Ewell | Walter Cunningham | Heck Tate
easy | What is the name of Scout's brother? | Jem | Dill | Walter | Burris
medium | In which town is the story set? | Maycomb | Montgomery | Macon | Meridian
medium | Whom does Atticus defend in court? | Tom Robinson | Bob Ewell | Boo Radley | Walter Cunningham
medium | Where do the children find small presents? | In a hole in a tree | Under the porch | In the church | At school
medium | Who is the Finches' cook, who helps raise the children? | Calpurnia | Alexandra | Maudie | Rachel
hard | Why does Atticus say it is a sin to kill a mockingbird? | They only make music for us | They are very rare | They bring good luck | They eat the insects
hard | What is Scout's real name? | Jean Louise | Mary Alice | Anna Louise | Emma Jean
hard* | Who saves the children from Bob Ewell? | Boo Radley | Atticus | Heck Tate | Tom Robinson
""",
("The Hunger Games", "Suzanne Collins"): """
easy | Why does Katniss go to the Games? | To take her sister's place | To win money | She is forced by the mayor | To find her father
easy | What is Katniss's best weapon? | Bow and arrow | Sword | Axe | Spear
easy | Which district is Katniss from? | District 12 | District 1 | District 11 | District 13
easy | Who is the boy chosen with Katniss? | Peeta | Gale | Cato | Finnick
medium | What is the main industry of Katniss's district? | Coal | Fishing | Grain | Electricity
medium | Who is the only living winner from their district, and now their mentor? | Haymitch | Cinna | Caesar | Seneca
medium | What did Peeta give Katniss years ago when she was starving? | Bread | Money | A coat | Apples
medium | Which bird is on Katniss's pin? | A mockingjay | An eagle | A swan | A raven
hard | What is Katniss's score after her private session with the Gamemakers? | 11 | 8 | 10 | 12
hard | Which young girl from District 11 becomes Katniss's friend? | Rue | Glimmer | Clove | Prim
hard* | What do Katniss and Peeta threaten to eat at the end? | Poisonous berries | Mushrooms | Roots | Leaves | They are called nightlock.
""",
("The Alchemist", "Paulo Coelho"): """
easy | What is Santiago's job at the start? | Shepherd | Sailor | Baker | Soldier
easy | Where does Santiago dream that a treasure is hidden? | At the pyramids of Egypt | In Rome | On an island | In a castle
easy | In which country does the story begin? | Spain | Brazil | Morocco | Egypt
medium | Who is the king who gives Santiago two stones? | Melchizedek | Solomon | Midas | Arthur
medium | What happens to Santiago when he arrives in Tangier? | He is robbed | He falls ill | He is arrested | He gets married
medium | What kind of shop does Santiago work in? | A crystal shop | A bookshop | A carpet shop | A bakery
medium | Whom does Santiago fall in love with at the oasis? | Fatima | Maria | Layla | Aisha
medium | What does the book call the thing you are meant to do in life? | Your Personal Legend | Your Great Work | Your Inner Star | Your Golden Path
hard | What are the two stones called? | Urim and Thummim | Alpha and Omega | Sol and Luna | Yes and No
hard | Whom does Santiago travel with who wants to learn alchemy? | An Englishman | A Frenchman | An American | An Italian
hard* | Where is the treasure really buried? | At the ruined church in Spain | Under a pyramid | At the oasis | In the crystal shop
""",
("The Fault in Our Stars", "John Green"): """
easy | Where do Hazel and Augustus meet? | At a support group | At school | In hospital | At a party
easy | What does Hazel always have with her to breathe? | An oxygen tank | An inhaler | A mask | A pump
easy | Which city do Hazel and Augustus travel to? | Amsterdam | Paris | London | Rome
medium | What is Hazel's favourite book? | An Imperial Affliction | The Price of Dawn | The Great Gatsby | Infinite Summer
medium | Who wrote Hazel's favourite book? | Peter Van Houten | Patrick Green | Isaac Waters | Max Mayhem
medium | What does Augustus put in his mouth but never light? | A cigarette | A match | A candle | A pipe | He calls it a metaphor.
medium | What happens to their friend Isaac? | He loses his sight | He loses a leg | He moves away | He stops speaking
medium | Which sport did Augustus use to play? | Basketball | Football | Tennis | Swimming
hard | What is Hazel's middle name, which Augustus likes to use? | Grace | Rose | Anne | Marie
hard | Which famous house do they visit on their trip? | Anne Frank's | Rembrandt's | Van Gogh's | Shakespeare's
hard* | Who dies near the end of the book? | Augustus | Hazel | Isaac | Van Houten
""",
("Gone Girl", "Gillian Flynn"): """
easy | On which day does Amy disappear? | Their wedding anniversary | Her birthday | Christmas Day | New Year's Eve | It is their fifth anniversary.
easy | Who becomes the main suspect? | Her husband, Nick | Her father | Her neighbour | Her boss
easy | Who takes turns telling the story? | Nick and Amy | Nick and his sister | Amy and her mother | Two detectives
medium | What does Nick own with his sister? | A bar | A bookshop | A restaurant | A farm
medium | What is the name of Nick's twin sister? | Margo | Marybeth | Andie | Rhonda | He calls her Go.
medium | Which books did Amy's parents write about her? | Amazing Amy | Awesome Amy | Little Amy | Amy Knows Best
medium | What does Amy make for Nick every anniversary? | A treasure hunt | A cake | A painting | A photo album
medium | From which city did the couple move to Missouri? | New York | Chicago | Boston | Los Angeles
hard | What is the name of the lawyer Nick hires? | Tanner Bolt | Desi Collings | Jim Gilpin | Rand Elliott
hard | What was Nick's job before he lost it? | Magazine writer | Teacher | Banker | Photographer
hard* | What is the truth about Amy's diary? | She made most of it up | Nick wrote it | Her mother wrote it | It belongs to someone else
""",
("The Kite Runner", "Khaled Hosseini"): """
easy | In which city does Amir grow up? | Kabul | Karachi | Tehran | Delhi
easy | What is Hassan very good at? | Finding where a cut kite will land | Writing stories | Riding horses | Playing chess
easy | What does Amir call his father? | Baba | Ali | Agha | Rahim
medium | What does Amir want to become? | A writer | A doctor | A soldier | A pilot
medium | What weapon does Hassan use to defend Amir? | A slingshot | A knife | A stick | A stone
medium | Which bully threatens Amir and Hassan? | Assef | Sohrab | Farid | Rahim
medium | To which country do Amir and his father move? | The United States | Germany | Britain | Canada
medium | Whom does Amir marry? | Soraya | Sanaubar | Farzana | Jamila
hard | What does Amir hide under Hassan's mattress? | A watch and money | A letter | A kite | A book
hard | Where does Baba work after they emigrate? | At a petrol station | In a bank | In a school | At an airport
hard* | What was Hassan to Amir, as he learns years later? | His half-brother | His cousin | His nephew | His uncle
""",
("The Book Thief", "Markus Zusak"): """
easy | Who tells the story? | Death | Liesel | Max | Rudy
easy | In which country is the story set? | Germany | Austria | Poland | France
easy | Whom do the Hubermanns hide in their basement? | Max | Rudy | Hans Junior | Walter
medium | Which instrument does Hans play? | Accordion | Violin | Piano | Trumpet
medium | What is the first book that Liesel steals? | The Grave Digger's Handbook | The Shoulder Shrug | The Whistler | Mein Kampf
medium | Which athlete does Rudy pretend to be? | Jesse Owens | Carl Lewis | Paavo Nurmi | Max Schmeling
medium | In whose house does Liesel find a large library? | The mayor's | The doctor's | The teacher's | The baker's
medium | What does Rosa do to earn money? | Washes other people's clothes | Sells bread | Teaches music | Sews uniforms
hard | On which street does Liesel live? | Himmel Street | Munich Street | Grande Street | Berlin Street | "Himmel" means heaven.
hard | What does Rudy keep asking Liesel for? | A kiss | A book | An apple | A letter
hard* | Why does Liesel survive the bombing? | She is writing in a basement | She is at school | She is in Munich | She is hiding in a church
""",
("It Ends with Us", "Colleen Hoover"): """
easy | Which city does Lily move to? | Boston | New York | Chicago | Seattle
easy | What kind of shop does Lily open? | A flower shop | A bookshop | A bakery | A clothes shop
easy | What is Ryle's job? | Neurosurgeon | Lawyer | Teacher | Chef
medium | Where do Lily and Ryle meet? | On a rooftop | In a café | At a wedding | On a train
medium | Who was Lily's first love? | Atlas | Marshall | Ryle | Josh
medium | To whom does young Lily address her diaries? | Ellen DeGeneres | Oprah Winfrey | Her grandmother | Taylor Swift
medium | Who is Allysa? | Ryle's sister | Lily's cousin | Atlas's wife | Lily's boss
medium | What is Atlas's job as an adult? | Chef | Doctor | Builder | Police officer
hard | What does the magnet that Atlas gives Lily say? | Better in Boston | Home sweet home | Just keep swimming | Forever young
hard | In which state did Lily grow up? | Maine | Ohio | Texas | Florida
hard* | Who is Lily's baby named after? | Ryle's brother | Lily's mother | Atlas's uncle | Lily's father
""",
("The Lightning Thief", "Rick Riordan"): """
easy | Who is Percy's father? | Poseidon | Zeus | Hades | Ares
easy | What kind of creature is Percy's friend Grover? | A satyr | A centaur | A cyclops | A nymph
easy | Whose child is Annabeth? | Athena's | Aphrodite's | Demeter's | Artemis's
easy | What has been stolen? | Zeus's lightning bolt | Poseidon's trident | Athena's shield | Apollo's lyre
medium | What is the name of the camp for young heroes? | Camp Half-Blood | Camp Olympus | Camp Jupiter | Camp Hero
medium | What does Percy's sword look like when it's hidden? | A pen | A watch | A coin | A ring
medium | Whom does Percy fight on the hill outside the camp? | The Minotaur | A dragon | The Hydra | A giant
medium | Which god runs the camp as a punishment? | Dionysus | Hermes | Apollo | Hephaestus
hard | In which city is the entrance to the Underworld? | Los Angeles | Las Vegas | New York | Denver
hard | What is the name of Percy's sword? | Riptide | Backbiter | Stormbreaker | Wavecutter
hard* | Who is the real thief? | Luke | Clarisse | Grover | Annabeth
""",
("The Da Vinci Code", "Dan Brown"): """
easy | In which museum does the story begin? | The Louvre | The British Museum | The Prado | The Uffizi
easy | What does Robert Langdon teach? | Symbols | Chemistry | Music | Law
easy | Who helps Langdon solve the mystery? | Sophie Neveu | Vittoria Vetra | Katherine Solomon | Sienna Brooks
medium | Who is murdered at the start? | The museum's curator | A priest | A painter | A detective
medium | Whose granddaughter is Sophie? | Jacques Saunière's | Leigh Teabing's | Bezu Fache's | Andre Vernet's
medium | What object holds a secret message and opens with a code word? | A cryptex | A compass | A music box | A sundial
medium | What is Sophie's job? | Police codebreaker | Art teacher | Journalist | Museum guide
medium | Which legendary object is everyone looking for? | The Holy Grail | The Ark of the Covenant | Excalibur | The Golden Fleece
hard | What is the name of the monk who hunts them? | Silas | Aringarosa | Rémy | Fache
hard | Which secret society protects the secret? | The Priory of Sion | The Illuminati | The Freemasons | The Rosicrucians
hard* | Who is the "Teacher"? | Leigh Teabing | Bishop Aringarosa | Bezu Fache | André Vernet
""",
("Jane Eyre", "Charlotte Brontë"): """
easy | What job does Jane take at Thornfield? | Governess | Cook | Nurse | Maid
easy | Who is the master of Thornfield? | Mr Rochester | Mr Brocklehurst | Mr Rivers | Mr Reed
easy | Who raises Jane as a child, and treats her badly? | Her aunt, Mrs Reed | Her grandmother | Her stepfather | A priest
medium | What is the name of the school Jane is sent to? | Lowood | Gateshead | Ferndean | Whitcross
medium | Which school friend of Jane's dies young? | Helen Burns | Adèle Varens | Blanche Ingram | Diana Rivers
medium | Who is Jane's young pupil? | Adèle | Georgiana | Eliza | Mary
medium | In which room is young Jane locked as a punishment? | The red room | The attic | The cellar | The library
medium | Which servant is blamed for the strange laughter? | Grace Poole | Mrs Fairfax | Bessie | Leah
hard | Which clergyman asks Jane to go with him to India? | St John Rivers | Mr Brocklehurst | Mr Briggs | Mr Mason
hard | What does Mr Rochester dress up as to trick his guests? | A fortune-teller | A soldier | A beggar | A priest
hard* | Who is hidden in the attic? | Mr Rochester's wife | His sister | His mother | A prisoner
""",
("Dracula", "Bram Stoker"): """
easy | Where is Count Dracula's castle? | Transylvania | Scotland | Greece | Russia
easy | What is Jonathan Harker's job? | Solicitor | Doctor | Sailor | Priest
easy | Which professor knows how to fight vampires? | Van Helsing | Seward | Renfield | Holmwood
medium | How is the story told? | Through letters and diaries | By Dracula | By one old man | As a play
medium | What does Harker notice about Dracula and the mirror? | He has no reflection | He breaks it | He looks young in it | He covers it
medium | Who is Jonathan Harker's fiancée? | Mina | Lucy | Agatha | Rosa
medium | What does Dr Seward run? | An asylum | A hospital for soldiers | A school | A prison
medium | Which patient eats flies and spiders? | Renfield | Morris | Swales | Hawkins
hard | In which English town does Dracula's ship arrive? | Whitby | Dover | Brighton | Plymouth
hard | What is the name of the ship that brings Dracula to England? | The Demeter | The Pequod | The Nautilus | The Hispaniola
hard* | Who becomes a vampire in England? | Lucy | Mina | Dr Seward | Mrs Harker's aunt
""",
}


def rows():
    """The lines above, in the same form as SAMPLE_QUESTIONS."""
    result = []
    for (title, author), block in [*STORIES.items(), *POPULAR.items()]:
        for line in block.strip().splitlines():
            parts = [part.strip() for part in line.split("|")]
            level, text, right, wrong_1, wrong_2, wrong_3 = parts[:6]
            why = parts[6] if len(parts) > 6 else ""
            result.append((title, author, level.rstrip("*"), level.endswith("*"),
                           text, right, wrong_1, wrong_2, wrong_3, why))
    return result
