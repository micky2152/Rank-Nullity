# Rank–Nullity Guessing Game

An interactive Streamlit web app that challenges you to guess the rank and nullity
of a randomly generated (or custom) matrix. Reveal the full reduced row echelon form
(RREF) calculation to understand exactly how the true answer is computed.

## Getting started

1. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Launch the Streamlit app:

   ```bash
   streamlit run app.py
   ```

3. Open the provided local URL in your browser and start playing!

## Features

- Randomly generate matrices with a bias toward small square sizes.
- Enter your own custom matrix directly in the browser.
- Guess the rank and nullity, then instantly see how close you were.
- Expand the detailed RREF walkthrough to follow every elimination step with exact fractions.
