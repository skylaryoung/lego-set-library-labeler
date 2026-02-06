# LEGO Set Label Maker 

I needed a way to keep track of LEGO sets my kids got tired of and set aside.  So I decided to have them take them apart and put them into a family library in case they want to build something again in the future.  This method keeps the pieces together and everything tidy.

To make it even tidier I wrote this utility to generate 4"x3" (Avery 5453) color labels for the sets. 
It fetches data from the Rebrickable API and composes a label including box art and set details.

![Example of single label for set 42640](assets/img/examples/42640_label.png)

Current details it fetches:

* Set Number
* Set Name
* Year
* Theme (and logo if available)
* Piece Count
* Minifig Count

It will generate a multi-page PDF document with all of the labels set up for printing 2 to a page on standard label paper.

![Example of multi-label PDF output](assets/img/examples/multi-label_pdf.png)

## Installation

1. **Clone the Repo:**
   ```bash
   git clone [https://github.com/your-username/lego-label-maker.git](https://github.com/your-username/lego-label-maker.git)
   cd lego-label-maker
1. **Setup Virtual Environment**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate  # Windows: .venv\Scripts\activate
1. **Install Dependencies**
    ```bash
    pip3 install -r requirements.txt
1. **Configuration**
    * Copy .env.example to .env.
    ```bash
    cp .env.example .env
    ```

    * Add your Rebrickable API Key to the .env file.


## Usage
1. Run the script by passing one or more LEGO set numbers as arguments:
    ```bash
    python3 src/main.py 10265 10295 75192
    ```
1. The output will output `labels_batch.pdf` (4"x6" multi-page PDF) for printing on Avery 5453 label paper.
