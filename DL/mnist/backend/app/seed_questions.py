"""The 35-question seed bank (spec PART 3.4).

Every question has been validated for: correct answer, unambiguous wording,
an explanation that supports the answer, and an ``expected_digit_count`` that
matches the number of digits in the answer.

``expected_digit_count`` drives how many independent canvases the UI renders.
"""

from __future__ import annotations

# Each entry → one row in ``questions``. ``category`` is a slug (see app.content).
QUESTIONS: list[dict] = [
    # ---------------------------------------------------------------- The Thinker
    {
        "id": "T01",
        "title": "The Clock Tower",
        "prompt": (
            "A clock takes 5 seconds to strike 6 times. How many seconds would it "
            "take to strike 12 times? (The intervals between strikes are equal.)"
        ),
        "category": "thinker",
        "difficulty": "easy",
        "correct_answer": "11",
        "expected_digit_count": 2,
        "hint": "Count the intervals between strikes, not the strikes themselves.",
        "explanation": (
            "6 strikes have 5 equal intervals in 5 seconds, so each interval is 1 "
            "second. 12 strikes have 11 intervals, giving 11 seconds."
        ),
    },
    {
        "id": "T02",
        "title": "The Runaway Sheep",
        "prompt": "A farmer has 17 sheep. All but 9 run away. How many sheep remain?",
        "category": "thinker",
        "difficulty": "easy",
        "correct_answer": "9",
        "expected_digit_count": 1,
        "hint": "Read the sentence very literally.",
        "explanation": "\"All but 9\" means every sheep except 9 ran away, so 9 remain.",
    },
    {
        "id": "T03",
        "title": "The Overtake",
        "prompt": "In a race you overtake the runner in second place. What position are you now in?",
        "category": "thinker",
        "difficulty": "easy",
        "correct_answer": "2",
        "expected_digit_count": 1,
        "hint": "You take the overtaken runner's place.",
        "explanation": "By overtaking second place, you move into second place yourself.",
    },
    {
        "id": "T04",
        "title": "Months With 28 Days",
        "prompt": "How many months of the year have at least 28 days?",
        "category": "thinker",
        "difficulty": "easy",
        "correct_answer": "12",
        "expected_digit_count": 2,
        "hint": "\"At least\" is the key phrase.",
        "explanation": "Every month has at least 28 days, so all 12 months qualify.",
    },
    {
        "id": "T05",
        "title": "The Handshake Problem",
        "prompt": (
            "Six students each shake hands with every other student exactly once. "
            "How many handshakes take place in total?"
        ),
        "category": "thinker",
        "difficulty": "medium",
        "correct_answer": "15",
        "expected_digit_count": 2,
        "hint": "Counting pairs: 5+4+3+2+1.",
        "explanation": (
            "Each pair of students shakes once. With 6 students that is C(6,2) "
            "= 6×5/2 = 15 handshakes."
        ),
    },
    # ---------------------------------------------------------- The Mathematician
    {
        "id": "M01",
        "title": "Descending Gaps",
        "prompt": "What number comes next: 48, 45, 39, 30, 18, ?",
        "category": "mathematician",
        "difficulty": "easy",
        "correct_answer": "3",
        "expected_digit_count": 1,
        "hint": "Look at the differences between consecutive terms.",
        "explanation": (
            "The differences are −3, −6, −9, −12, −15 (growing by 3). "
            "18 − 15 = 3."
        ),
    },
    {
        "id": "M02",
        "title": "The Fibonacci Trail",
        "prompt": "What number comes next: 1, 1, 2, 3, 5, 8, 13, ?",
        "category": "mathematician",
        "difficulty": "medium",
        "correct_answer": "21",
        "expected_digit_count": 2,
        "hint": "Each term is the sum of the previous two.",
        "explanation": "This is the Fibonacci sequence: 8 + 13 = 21.",
    },
    {
        "id": "M03",
        "title": "Cubes and Squares",
        "prompt": "What number comes next: 2, 12, 36, 80, 150, ?",
        "category": "mathematician",
        "difficulty": "hard",
        "correct_answer": "252",
        "expected_digit_count": 3,
        "hint": "Try n³ + n² for n = 1, 2, 3, …",
        "explanation": (
            "Each term is n³ + n²: 1+1=2, 8+4=12, 27+9=36, 64+16=80, 125+25=150, "
            "so the next is 216+36 = 252."
        ),
    },
    {
        "id": "M04",
        "title": "Perfect Squares",
        "prompt": "What number comes next: 1, 4, 9, 16, 25, ?",
        "category": "mathematician",
        "difficulty": "medium",
        "correct_answer": "36",
        "expected_digit_count": 2,
        "hint": "These are squares of consecutive integers.",
        "explanation": "These are 1², 2², 3², 4², 5² … so the next is 6² = 36.",
    },
    {
        "id": "M05",
        "title": "Doubling Plus One",
        "prompt": "What number comes next: 3, 7, 15, 31, 63, ?",
        "category": "mathematician",
        "difficulty": "medium",
        "correct_answer": "127",
        "expected_digit_count": 3,
        "hint": "Each term is 2× the previous term plus 1.",
        "explanation": "Each term doubles and adds 1: 63×2 + 1 = 127.",
    },
    # -------------------------------------------------- The Mathematician's Lab
    {
        "id": "L01",
        "title": "The Notebook and Pen",
        "prompt": (
            "A notebook and a pen cost €1.10 together. The pen costs €1.00 more than "
            "the notebook. How many cents does the notebook cost?"
        ),
        "category": "mathematicians-lab",
        "difficulty": "medium",
        "correct_answer": "5",
        "expected_digit_count": 1,
        "hint": "Let the notebook be x; the pen is x + 1.00.",
        "explanation": (
            "x + (x + 1.00) = 1.10 → 2x = 0.10 → x = 0.05, i.e. 5 cents."
        ),
    },
    {
        "id": "L02",
        "title": "Up Then Down",
        "prompt": (
            "A €100 product rises in price by 20%, and the new price then falls by "
            "20%. What is the final price in euros?"
        ),
        "category": "mathematicians-lab",
        "difficulty": "medium",
        "correct_answer": "96",
        "expected_digit_count": 2,
        "hint": "The second 20% is taken from the higher price.",
        "explanation": "100 × 1.20 = 120, then 120 × 0.80 = 96.",
    },
    {
        "id": "L03",
        "title": "The Remainder Hunt",
        "prompt": (
            "What is the smallest positive multiple of 60 that leaves a remainder of "
            "1 when divided by 7?"
        ),
        "category": "mathematicians-lab",
        "difficulty": "hard",
        "correct_answer": "120",
        "expected_digit_count": 3,
        "hint": "60 ≡ 4 (mod 7). Solve 4k ≡ 1 (mod 7).",
        "explanation": (
            "60k ≡ 1 (mod 7) with 60 ≡ 4 gives 4k ≡ 1, so k ≡ 2. The smallest is "
            "k = 2 → 120, and 120 = 7×17 + 1."
        ),
    },
    {
        "id": "L04",
        "title": "Reverse Difference",
        "prompt": (
            "A two-digit number has digits that add up to 9, and it is 27 greater "
            "than the number formed by reversing its digits. What is the number?"
        ),
        "category": "mathematicians-lab",
        "difficulty": "medium",
        "correct_answer": "63",
        "expected_digit_count": 2,
        "hint": "Difference of 27 means the tens digit is 3 more than the units digit.",
        "explanation": (
            "a + b = 9 and 9(a − b) = 27 → a − b = 3, so a = 6 and b = 3 → 63."
        ),
    },
    {
        "id": "L05",
        "title": "Divide by Half",
        "prompt": "Divide 30 by half and then add 10. What is the result?",
        "category": "mathematicians-lab",
        "difficulty": "easy",
        "correct_answer": "70",
        "expected_digit_count": 2,
        "hint": "\"Divide by half\" means divide by 0.5.",
        "explanation": "30 ÷ 0.5 = 60, and 60 + 10 = 70.",
    },
    # ------------------------------------------------------------- The Observer
    {
        "id": "V01",
        "title": "Squares in a 3×3 Grid",
        "prompt": "Count every square of any size in a 3×3 grid of unit squares. How many squares are there?",
        "category": "observer",
        "difficulty": "medium",
        "correct_answer": "14",
        "expected_digit_count": 2,
        "hint": "Count 1×1, 2×2 and 3×3 squares separately.",
        "explanation": "1×1: 9, 2×2: 4, 3×3: 1, giving 9 + 4 + 1 = 14 squares.",
    },
    {
        "id": "V02",
        "title": "The Painted Cube",
        "prompt": (
            "A cube is painted on all outer faces and then cut into 27 equal smaller "
            "cubes. How many small cubes have exactly two painted faces?"
        ),
        "category": "observer",
        "difficulty": "hard",
        "correct_answer": "12",
        "expected_digit_count": 2,
        "hint": "Exactly-two-painted cubes are the edge pieces.",
        "explanation": (
            "A 3×3×3 split has 12 edges, and each edge cube has exactly two painted "
            "faces, so 12 cubes."
        ),
    },
    {
        "id": "V03",
        "title": "Rectangles in a 2×3 Grid",
        "prompt": "Count every rectangle of any size in a 2×3 grid of unit squares. How many rectangles are there?",
        "category": "observer",
        "difficulty": "medium",
        "correct_answer": "18",
        "expected_digit_count": 2,
        "hint": "Choose 2 of 3 horizontal lines and 2 of 4 vertical lines.",
        "explanation": "C(3,2) × C(4,2) = 3 × 6 = 18 rectangles.",
    },
    {
        "id": "V04",
        "title": "Squares in a 4×4 Grid",
        "prompt": "Count every square of any size in a 4×4 grid of unit squares. How many squares are there?",
        "category": "observer",
        "difficulty": "hard",
        "correct_answer": "30",
        "expected_digit_count": 2,
        "hint": "Sum 4² + 3² + 2² + 1².",
        "explanation": "16 + 9 + 4 + 1 = 30 squares.",
    },
    {
        "id": "V05",
        "title": "The Opposite Face",
        "prompt": "On a standard six-sided die, the numbers on opposite faces always add to 7. What number is opposite the 2?",
        "category": "observer",
        "difficulty": "easy",
        "correct_answer": "5",
        "expected_digit_count": 1,
        "hint": "Opposite faces sum to 7.",
        "explanation": "Opposite faces add to 7, so the face opposite 2 is 7 − 2 = 5.",
    },
    # ------------------------------------------------------------- The Explorer
    {
        "id": "E01",
        "title": "The Wall Comes Down",
        "prompt": "In which year did the Berlin Wall fall?",
        "category": "explorer",
        "difficulty": "easy",
        "correct_answer": "1989",
        "expected_digit_count": 4,
        "hint": "The same year as the Romanian Revolution.",
        "explanation": "The Berlin Wall fell in 1989.",
        "source_reference": "Encyclopaedia Britannica — Berlin Wall.",
    },
    {
        "id": "E02",
        "title": "One Small Step",
        "prompt": "In which year did humans first land on the Moon?",
        "category": "explorer",
        "difficulty": "easy",
        "correct_answer": "1969",
        "expected_digit_count": 4,
        "hint": "Apollo 11.",
        "explanation": "Apollo 11 landed on the Moon in 1969.",
        "source_reference": "NASA — Apollo 11 mission overview.",
    },
    {
        "id": "E03",
        "title": "Algerian Independence",
        "prompt": "In which year did Algeria gain independence?",
        "category": "explorer",
        "difficulty": "easy",
        "correct_answer": "1962",
        "expected_digit_count": 4,
        "hint": "Between the Moon landing and World War II.",
        "explanation": "Algeria gained independence from France in 1962.",
        "source_reference": "Encyclopaedia Britannica — Algeria.",
    },
    {
        "id": "E04",
        "title": "The End of a War",
        "prompt": "In which year did World War II end?",
        "category": "explorer",
        "difficulty": "medium",
        "correct_answer": "1945",
        "expected_digit_count": 4,
        "hint": "The year the United Nations was founded.",
        "explanation": "World War II ended in 1945.",
        "source_reference": "Encyclopaedia Britannica — World War II.",
    },
    {
        "id": "E05",
        "title": "The First iPhone",
        "prompt": "In which year was the first iPhone introduced?",
        "category": "explorer",
        "difficulty": "medium",
        "correct_answer": "2007",
        "expected_digit_count": 4,
        "hint": "The same year the first-generation iPhone went on sale in June.",
        "explanation": "Apple introduced the first iPhone in 2007.",
        "source_reference": "Apple press release, January 9, 2007.",
    },
    # ------------------------------------------------------------ The Scientist
    {
        "id": "S01",
        "title": "Carbon's Number",
        "prompt": "What is the atomic number of carbon?",
        "category": "scientist",
        "difficulty": "easy",
        "correct_answer": "6",
        "expected_digit_count": 1,
        "hint": "Carbon has six protons.",
        "explanation": "Carbon has 6 protons, so its atomic number is 6.",
        "source_reference": "IUPAC periodic table of the elements.",
    },
    {
        "id": "S02",
        "title": "Counting Bones",
        "prompt": "How many bones are in a typical adult human skeleton?",
        "category": "scientist",
        "difficulty": "easy",
        "correct_answer": "206",
        "expected_digit_count": 3,
        "hint": "Babies have more; many fuse as we grow.",
        "explanation": "An adult human skeleton has 206 bones.",
        "source_reference": "Gray's Anatomy.",
    },
    {
        "id": "S03",
        "title": "Moons of Mars",
        "prompt": "How many natural moons does Mars have?",
        "category": "scientist",
        "difficulty": "easy",
        "correct_answer": "2",
        "expected_digit_count": 1,
        "hint": "Their names are Phobos and Deimos.",
        "explanation": "Mars has 2 natural moons: Phobos and Deimos.",
        "source_reference": "NASA Mars facts.",
    },
    {
        "id": "S04",
        "title": "A Water Molecule",
        "prompt": "How many atoms make up a single molecule of water (H₂O)?",
        "category": "scientist",
        "difficulty": "easy",
        "correct_answer": "3",
        "expected_digit_count": 1,
        "hint": "Two hydrogens and one oxygen.",
        "explanation": "H₂O contains 2 hydrogen atoms and 1 oxygen atom: 3 atoms.",
        "source_reference": "IUPAC chemical nomenclature.",
    },
    {
        "id": "S05",
        "title": "How Many Elements",
        "prompt": "How many chemical elements are officially recognised on the periodic table?",
        "category": "scientist",
        "difficulty": "medium",
        "correct_answer": "118",
        "expected_digit_count": 3,
        "hint": "The last confirmed element is oganesson.",
        "explanation": "The periodic table currently lists 118 confirmed elements.",
        "source_reference": "IUPAC, 2016 (oganesson).",
    },
    # ----------------------------------------------------------- The Strategist
    {
        "id": "P01",
        "title": "Two Coins",
        "prompt": "When two fair coins are flipped, how many equally likely outcomes are possible?",
        "category": "strategist",
        "difficulty": "easy",
        "correct_answer": "4",
        "expected_digit_count": 1,
        "hint": "List them: HH, HT, TH, TT.",
        "explanation": "Each coin has 2 outcomes, so 2 × 2 = 4 equally likely outcomes.",
    },
    {
        "id": "P02",
        "title": "Dice Sum of Seven",
        "prompt": "Two fair dice are rolled. How many ordered outcomes produce a total of 7?",
        "category": "strategist",
        "difficulty": "medium",
        "correct_answer": "6",
        "expected_digit_count": 1,
        "hint": "Count pairs (1,6), (2,5), …",
        "explanation": "The pairs are (1,6), (2,5), (3,4), (4,3), (5,2), (6,1): 6 outcomes.",
    },
    {
        "id": "P03",
        "title": "Four in a Row",
        "prompt": "In how many different orders can four people be seated in a row of four seats?",
        "category": "strategist",
        "difficulty": "medium",
        "correct_answer": "24",
        "expected_digit_count": 2,
        "hint": "It is 4 × 3 × 2 × 1.",
        "explanation": "The number of arrangements is 4! = 24.",
    },
    {
        "id": "P04",
        "title": "Binary to Decimal",
        "prompt": "Convert the binary number 101101 into decimal.",
        "category": "strategist",
        "difficulty": "medium",
        "correct_answer": "45",
        "expected_digit_count": 2,
        "hint": "Powers of two: 32, 16, 8, 4, 2, 1.",
        "explanation": "101101₂ = 32 + 0 + 8 + 4 + 0 + 1 = 45.",
    },
    {
        "id": "P05",
        "title": "Bits in a Byte",
        "prompt": "How many bits are there in a standard byte?",
        "category": "strategist",
        "difficulty": "easy",
        "correct_answer": "8",
        "expected_digit_count": 1,
        "hint": "It is a power of two.",
        "explanation": "One byte contains 8 bits.",
    },
]
