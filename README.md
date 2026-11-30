# Contextual Dynamics Lab Website

The official website for the Contextual Dynamics Lab at Dartmouth College, hosted on GitHub Pages.

**Live site:** [https://context-lab.com](https://context-lab.com)

## Table of Contents

- [Site Structure](#site-structure)
- [Design & Theming](#design--theming)
- [Pages](#pages)
- [JavaScript Components](#javascript-components)
- [Forms](#forms)
- [Automated Content Generation](#automated-content-generation)
- [CV Auto-Generation](#cv-auto-generation)
- [Adding Content (Legacy/Manual Method)](#adding-content-legacymanual-method)
- [Adding Hand-Drawn Borders to Images](#adding-hand-drawn-borders-to-images)
- [Mobile Responsiveness](#mobile-responsiveness)
- [Deployment](#deployment)
- [Browser Support](#browser-support)
- [Credits](#credits)

## Site Structure

```
contextlab.github.io/
├── index.html          # Homepage with animated brain
├── research.html       # Research interests and projects
├── people.html         # Current members and alumni (auto-generated)
├── publications.html   # Papers, talks, posters, materials (auto-generated)
├── software.html       # Open-source software projects (auto-generated)
├── contact.html        # Contact form
├── news.html           # Lab news and updates
├── css/
│   └── style.css       # Main stylesheet
├── js/
│   └── main.js         # Interactive components
├── images/
│   ├── brain/          # Animated brain frames
│   ├── people/         # Team member photos
│   ├── publications/   # Publication thumbnails
│   └── software/       # Software project images
├── documents/
│   ├── JRM_CV.tex      # CV LaTeX source (edit this!)
│   ├── JRM_CV.pdf      # Generated PDF (auto-built)
│   └── JRM_CV.html     # Generated HTML (auto-built)
├── data/               # Content source files (edit these!)
│   ├── publications.xlsx
│   ├── people.xlsx
│   └── software.xlsx
├── templates/          # HTML templates for auto-generation
│   ├── publications.html
│   ├── people.html
│   └── software.html
├── scripts/            # Build and validation scripts
│   ├── build.py        # Content page builder
│   ├── build_cv.py     # CV build orchestration
│   ├── extract_cv.py   # LaTeX-to-HTML parser
│   └── ...
└── tests/              # Automated tests
    └── ...
```

## Design & Theming

Site design by [Chameleon Studios](https://www.chamstudios.com/).

### Color Palette

The site uses a green-based color scheme defined in CSS variables:

```css
:root {
    --primary-green: rgb(0, 112, 60);        /* Main brand color */
    --primary-green-light: rgba(0, 112, 60, 0.6);
    --bg-green: rgba(0, 112, 60, 0.2);       /* Page backgrounds */
    --white: #FFFFFF;
    --dark-text: rgba(0, 0, 0, 0.7);
}
```

### Typography

- **Body text:** Nunito Sans (300 weight)
- **Headings:** Nunito Sans (300-700 weight), lowercase with letter-spacing
- Base font size: 14px with 1.7 line-height

### Key Design Elements

1. **Sticky Footer Navigation** - Fixed navigation bar at the bottom of the viewport
2. **Animated Brain** - Homepage features a rotating brain animation (GIF frames)
3. **Info Panel Toggle** - Homepage "i" button reveals lab description with smooth animation
4. **Modal Forms** - Contact and join-us forms appear in centered modals
5. **Publication Cards** - Hover effects reveal additional information

## Pages

### Homepage (index.html)
- Animated brain image that scales with viewport
- "Info" button toggles descriptive panel
- Brain and text resize responsively

### People (people.html)
- Lab director section
- Grid of current members
- "Join Us" modal for prospective members
- Alumni section with past lab members
- Collaborators list

### Publications (publications.html)
- Peer-reviewed articles with thumbnails
- Talks section with video/PDF links
- Course materials
- Conference abstracts and posters

### Contact (contact.html)
- Contact form (Formspree integration)
- Physical address and email

## JavaScript Components

Located in `js/main.js`:

- **initDropdowns()** - Dropdown menu behavior
- **initStickyNav()** - Footer nav visibility on scroll
- **initSlideshow()** - Image carousel with autoplay
- **initModal()** - Modal open/close handling
- **initSmoothScroll()** - Anchor link smooth scrolling
- **initInfoPanel()** - Homepage info toggle with animations
- **initContactForms()** - AJAX form submission
- **initMobileMenu()** - Mobile navigation toggle
- **initCustomValidation()** - Styled form validation messages

## Forms

Contact forms use [Formspree](https://formspree.io/) for processing. Form validation messages are styled to match the site's green theme.

To update the form endpoint:
1. Create a Formspree account
2. Create a new form
3. Replace the `action` URL in the form HTML

## Automated Content Generation

The publications, people, and software pages are **automatically generated** from Excel spreadsheets. This makes it easy to update content without editing HTML directly.

### How It Works

```
data/                          # Source data (edit these!)
├── publications.xlsx          # 104 publications
├── people.xlsx                # 95 people entries
└── software.xlsx              # 20 software items

templates/                     # HTML templates with markers
├── publications.html
├── people.html
└── software.html

scripts/                       # Build scripts
├── build.py                   # Master build script
├── build_publications.py
├── build_people.py
├── build_software.py
├── validate_data.py           # Data validation
├── pre_push_check.py          # Pre-push checks
└── utils.py                   # Shared utilities

# Generated output (don't edit directly!)
├── publications.html
├── people.html
└── software.html
```

### Updating Content

#### Adding a New Publication

1. Open `data/publications.xlsx` in Excel/Google Sheets
2. Go to the appropriate sheet (`papers`, `preprints`, `chapters`, or `other`)
3. Add a new row with:
   - `title` - Publication title
   - `title_url` - Link to paper (DOI, PDF, etc.)
   - `citation` - Full citation text (can include HTML links)
   - `image` - Thumbnail filename (optional, place image in `images/publications/`)
4. Save and push to GitHub (or run build locally)

#### Adding a New Team Member (Automated)

Use the onboarding script for the easiest experience:

```bash
cd scripts

# Basic onboarding (will auto-generate bio)
python onboard_member.py "First Last"

# With role and bio
python onboard_member.py "First Last" --rank "grad student" --bio "Bio text here..."

# With photo (searches Downloads, Desktop, images/people/)
python onboard_member.py "First Last" --photo headshot_filename

# With website
python onboard_member.py "First Last" --website "https://example.com"

# Bios are edited by Qwen 3.8 on chat.dartmouth.edu. When that service is down
# or DARTMOUTH_CHAT_API_KEY is not set, the same model on this machine is used
# instead (Ollama by default: `ollama pull qwen3.8:27b`; set CDL_LOCAL_LLM_URL
# and CDL_LOCAL_LLM_MODEL for another OpenAI-compatible local server).
# Skip LLM bio processing (use the bio as given, or a simple default)
python onboard_member.py "First Last" --skip-llm

# With GitHub integration (invite to ContextLab org and teams)
python onboard_member.py "First Last" --github username
python onboard_member.py "First Last" --github username --teams "supereeg,hypertools"

# With Google Calendar integration (share lab calendars)
python onboard_member.py "First Last" --gmail user@gmail.com

# Full onboarding with all integrations
python onboard_member.py "First Last" --rank "grad student" --github user --gmail user@gmail.com
```

The script will:
- Process the photo with a hand-drawn border (using face detection)
- Generate or edit the bio using a local LLM (gpt-oss-20b)
- Add the member to `people.xlsx`
- Add the member to `JRM_CV.tex`
- Update `lab_manual.tex` in the lab-manual submodule (if initialized)
- Invite to GitHub organization and teams (if `--github` provided)
- Share Google Calendars with appropriate permissions (if `--gmail` provided)
- Rebuild `people.html`

**GitHub Integration**: Requires `gh` CLI to be authenticated with org admin permissions. Uses fuzzy matching for team names (e.g., "supereeg" matches "Super EEG").

**Google Calendar Integration**: Requires service account credentials at `~/.config/cdl/google-credentials.json`. Run the script with `--gmail` to see setup instructions. Undergrads get read-only access to the main lab calendar; grad students and postdocs get write access. All members get write access to "out of lab" and "CDL resources" calendars.

**Idempotent**: Running twice with the same name updates the existing entry.

#### Adding a New Team Member (Manual)

1. Open `data/people.xlsx` in Excel/Google Sheets
2. Go to the `members` sheet
3. Add a new row with:
   - `name` - Person's name
   - `name_url` - Personal website (optional)
   - `role` - e.g., "grad student", "undergrad", "postdoc"
   - `bio` - Biography text
   - `image` - Photo filename (place photo in `images/people/`)
4. Save and push to GitHub

#### Offboarding a Team Member (Moving to Alumni)

Use the offboarding script to move members from active to alumni:

```bash
cd scripts

# Offboard a member (will prompt for confirmation)
python offboard_member.py "member name"

# Specify end year
python offboard_member.py "member name" --end-year 2025

# Skip confirmation prompt
python offboard_member.py "member name" -y

# List undergrads without photos
python offboard_member.py --list-no-photo
```

The script will:
- Move the member from `members` sheet to `alumni_undergrads` in `people.xlsx`
- Update `JRM_CV.tex` to add the end date
- Update `lab_manual.tex` in the lab-manual submodule (if initialized)
- Prompt to rebuild `people.html`

**Idempotent**: Running twice with the same name detects the member is already offboarded.

#### Reconciling People Data

The reconciliation tool compares member/alumni data across `people.xlsx` (source of truth), `JRM_CV.tex`, and the lab-manual's `lab_manual.tex`:

```bash
cd scripts

# Report discrepancies without making changes
python reconcile_people.py --dry-run

# Apply auto-fixes (people.xlsx entries missing from other sources)
python reconcile_people.py
```

The tool uses fuzzy name matching to catch spelling variations and nicknames. Discrepancies are categorized as:
- **Auto-resolved**: People in people.xlsx missing from CV or lab-manual (auto-added)
- **Flagged for review**: People in other sources missing from people.xlsx (requires manual review)

**Requires**: Lab-manual submodule initialized (`git submodule update --init`)

#### Adding Alumni (Manual)

1. Open `data/people.xlsx`
2. Go to the appropriate sheet:
   - `alumni_postdocs` - Former postdocs
   - `alumni_grads` - Former graduate students
   - `alumni_managers` - Former lab managers
   - `alumni_undergrads` - Former undergraduates
3. Add a row with:
   - `name` - Person's name
   - `name_url` - Personal website (optional)
   - `current_position` - e.g., "now at Google"
   - `current_position_url` - Link to current employer (optional)

#### Adding Software

1. Open `data/software.xlsx`
2. Go to the appropriate sheet (`python`, `javascript`, `swift`, or `matlab`)
3. Add a new row with:
   - `name` - Project name
   - `description` - Brief description
   - `github_link`, `pypi_link`, `docs_link`, `fileexchange_link` - Links (optional)
   - `extra_links` - Other links as `Label1:URL1;Label2:URL2` (optional)
   - `authors`, `year`, `author_roles` - Used for the CV's software list

Each sheet is one section of `software.html`, in sheet order. To add a language, add a sheet (its name becomes the section's id, jump link and "<name> code" heading) and an icon at `images/software/<name>-icon.png`; the build fails if the icon is missing. The CV lists every sheet's packages together, newest first.

### Building Locally

```bash
# Install dependencies
pip install -r requirements-build.txt

# Initialize lab-manual submodule (required for reconciliation)
git submodule update --init

# Validate data files
python scripts/validate_data.py

# Build all pages
python scripts/build.py

# Or run the full pre-push check
python scripts/pre_push_check.py
```

### Automatic Builds (GitHub Actions)

When you push changes to `data/`, `templates/`, `scripts/`, or `tests/` on the `main` branch, GitHub Actions automatically:

1. Lints the scripts with `ruff` (config in `ruff.toml`)
2. Type checks them with `mypy` (config in `mypy.ini`)
3. Validates all spreadsheet data
4. Rebuilds the HTML pages
5. Runs the test suite
6. Commits and pushes the regenerated HTML

Steps 1 and 2 run before the build, so a script that fails them never generates a page. `scripts/pre_push_check.py` runs the same six steps in the same order locally — keep the two in step, since a local check that passes what CI rejects is worse than none.

You can also manually trigger a build from the [Actions tab](https://github.com/ContextLab/contextlab.github.io/actions).

### Spreadsheet Field Reference

#### publications.xlsx

| Field | Required | Description |
|-------|----------|-------------|
| `title` | Yes | Publication title |
| `title_url` | No | Link to paper |
| `citation` | Yes | Full citation (HTML allowed) |
| `image` | No | Thumbnail filename |

#### people.xlsx - members sheet

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Person's name |
| `name_url` | No | Personal website |
| `role` | No | Role in lab |
| `bio` | No | Biography text |
| `image` | No | Photo filename |

#### people.xlsx - alumni sheets

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Person's name |
| `name_url` | No | Personal website |
| `current_position` | No | Current role/employer |
| `current_position_url` | No | Link to employer |

#### software.xlsx

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Project name |
| `description` | Yes | Brief description |
| `github_link` / `pypi_link` / `docs_link` / `fileexchange_link` | No | Links to repo, package, docs, File Exchange |
| `extra_links` | No | Other links, `Label1:URL1;Label2:URL2` |
| `authors`, `year`, `author_roles` | For the CV | Used by `cv_sync.py` |

### Tips

- **HTML in cells**: You can use HTML tags in spreadsheet cells (e.g., `<a href="...">`, `<em>`, `<strong>`)
- **Image files**: Place images in the appropriate `images/` subdirectory before referencing them
- **Validation**: Run `python scripts/validate_data.py` to check for missing required fields or broken image references
- **Don't edit generated HTML**: Changes to `publications.html`, `people.html`, and `software.html` in the root directory will be overwritten by the build system

---

## CV Auto-Generation

Jeremy Manning's CV is automatically compiled from LaTeX source into both PDF and HTML formats. The HTML version matches the PDF styling and includes a download button.

### How It Works

```
documents/
├── JRM_CV.tex          # LaTeX source (edit this!)
├── JRM_CV.pdf          # Generated PDF
└── JRM_CV.html         # Generated HTML

scripts/
├── build_cv.py         # Build orchestration
└── extract_cv.py       # Custom LaTeX-to-HTML parser

css/
└── cv.css              # CV-specific stylesheet

data/
└── DartmouthRuzicka-*.ttf  # Dartmouth Ruzicka fonts

.github/workflows/
└── build-cv.yml        # GitHub Actions automation
```

### Updating the CV

1. Edit `documents/JRM_CV.tex` in any LaTeX editor
2. Push to GitHub - the CV will be automatically rebuilt
3. Both PDF and HTML versions are generated and committed

### Building Locally

```bash
# Install dependencies
pip install -r requirements-build.txt

# Build CV (requires XeLaTeX)
cd scripts
python build_cv.py

# Run tests
python -m pytest tests/test_build_cv.py -v
```

### Custom LaTeX Parser

The `extract_cv.py` script provides a custom LaTeX-to-HTML converter that handles:

- **Text formatting**: `\textbf`, `\textit`, `\emph`, `\textsc`, `\ul`
- **Links**: `\href{url}{text}` → `<a href="url">text</a>`
- **Lists**: `etaremune` (reverse-numbered), `itemize`, `enumerate`
- **Multi-column**: `\begin{multicols}{2}` → CSS two-column layout
- **Sections**: `\section*`, `\subsection*` → semantic HTML headings
- **Special characters**: em-dashes, en-dashes, quotes, accented characters
- **Footnotes**: `\blfootnote{}` → section notes displayed inline
- **Block spacing**: `\\[0.1cm]` → visual block separators

### Key Functions in extract_cv.py

| Function | Purpose |
|-|-|
| `extract_document_body()` | Extract content between `\begin{document}` and `\end{document}` |
| `balanced_braces_extract()` | Parse nested LaTeX braces correctly |
| `convert_latex_formatting()` | Convert LaTeX commands to HTML |
| `parse_etaremune()` | Parse reverse-numbered publication lists |
| `extract_header_info()` | Extract name and contact information |
| `extract_sections()` | Split document into sections/subsections |
| `extract_footnote()` | Pull `\blfootnote{}` out of a section, returning `(footnote_html, remaining_content)` |
| `preprocess_content()` | Strip comments, the footnote, `\vspace`, and the "Last updated" line before parsing; returns `(footnote, cleaned_content)` |
| `render_section_content()` | Convert section content based on type |
| `generate_html()` | Assemble complete HTML document |

> `preprocess_content()` is the single entry point for footnote handling — it always
> returns the `(footnote, content)` pair, and `extract_footnote()` strips the
> `\blfootnote` it extracts, so a footnote never survives into the rendered body.

### CV Stylesheet (cv.css)

The stylesheet provides:

- **Dartmouth Ruzicka font** via `@font-face` declarations
- **Dartmouth green** color scheme: `rgb(0, 105, 62)`
- **Sticky download bar** at top of page
- **Responsive design** for tablet and mobile
- **Print styles** that match PDF appearance
- **Reverse-numbered lists** using native `<ol reversed>` support

### Automatic Builds (GitHub Actions)

The `build-cv.yml` workflow triggers when you push changes to:
- `documents/JRM_CV.tex`
- `scripts/build_cv.py` or `scripts/extract_cv.py`
- `css/cv.css`
- `.github/workflows/build-cv.yml`

The workflow:
1. Installs TeX Live and Dartmouth Ruzicka fonts
2. Compiles LaTeX to PDF using XeLaTeX
3. Converts LaTeX to HTML using the custom parser
4. Runs 61 automated tests
5. Commits and pushes the generated files

### Testing

The test suite (`tests/test_build_cv.py`) includes 61 tests covering:

- LaTeX formatting conversion
- Balanced brace parsing
- Section extraction
- HTML generation
- PDF compilation
- Content validation
- Link validation
- Edge cases

---

## Adding Content (Legacy/Manual Method)

> **Note:** For publications, people, and software pages, use the spreadsheet method above. The manual method below is for other pages or special cases.

### New Team Member (Manual)

1. Add photo to `images/people/` (recommended: 400x400px)
2. Edit `people.html`, add to appropriate section:

```html
<div class="team-member">
    <img src="images/people/name.jpg" alt="Name">
    <h3>name | role</h3>
    <p>Bio text here.</p>
</div>
```

### New Publication (Manual)

1. Add thumbnail to `images/publications/` (recommended: 500x500px with green border)
2. Edit `publications.html`, add to publications grid:

```html
<div class="publication-card">
    <img src="images/publications/thumbnail.png" alt="Paper title">
    <div class="publication-info">
        <h3>Paper Title</h3>
        <p>Authors (Year). Journal Name.</p>
        <a href="https://doi.org/..." target="_blank">PDF</a>
    </div>
</div>
```

### New Software Project (Manual)

1. Add screenshot to `images/software/`
2. Edit `software.html`, add to software grid

## Adding Hand-Drawn Borders to Images

Poster thumbnails and people photos use hand-drawn green borders for visual consistency. Use the `add_borders.py` script to add these borders to new images.

### Border Script Usage

```bash
# Process a single image
python scripts/add_borders.py photo.png output_dir/

# Process multiple images
python scripts/add_borders.py img1.png img2.jpg img3.png output_dir/

# Process a directory of images
python scripts/add_borders.py input_dir/ output_dir/

# Use face detection for smart cropping (recommended for profile photos)
python scripts/add_borders.py photo.jpg output_dir/ --face
```

### How It Works

The script:
1. Loads 10 hand-drawn border designs from `images/templates/WebsiteDoodles_Posters_v1.svg`
2. For each input image (PNG, JPG, JPEG):
   - Crops to square (centered, or face-centered with `--face`)
   - Resizes if larger than 1000px (preserving aspect ratio)
   - Selects a random border
   - Composites the border on top of the image
   - Makes areas outside the border transparent
3. Outputs a 500x500 PNG with ~41px transparent margins

### Adding New Poster Thumbnails

```bash
# Direct processing - no temp folders needed
python scripts/add_borders.py MyPoster.png images/publications/
```

Then update `data/publications.xlsx` with the image filename.

### Adding New People Photos

```bash
# Use --face for automatic face-centered cropping
python scripts/add_borders.py photo.jpg images/people/ --face
```

Then update `data/people.xlsx` with the image filename.

### Script Options

```bash
python scripts/add_borders.py --help

Options:
  inputs          Input PNG/JPG files or directories (one or more)
  output_dir      Directory to save output files
  --face          Use face detection to center crop on detected face
  --border-svg    Path to SVG with border designs (default: images/templates/WebsiteDoodles_Posters_v1.svg)
  --output-size   Output image size in pixels (default: 500)
```

### Requirements

The script requires:
- Python 3
- PIL/Pillow
- NumPy
- mediapipe (for `--face` option; model downloads automatically on first use)
- An SVG renderer for the border templates -- **any one** of:
  - `rsvg-convert`: `brew install librsvg` (macOS) / `sudo apt install librsvg2-bin` (Linux)
  - Inkscape: `winget install Inkscape.Inkscape` (Windows)
  - `pip install cairosvg` (any platform, no system package needed)

  `scripts/setup.sh` installs one automatically. Without any of them, photo
  processing fails with "No borders could be loaded!".

## Mobile Responsiveness

The site is fully responsive with breakpoints at:
- **768px** - Tablet layout
- **480px** - Mobile layout

Key mobile adaptations:
- Collapsible navigation menu
- Single-column layouts
- Adjusted font sizes
- Touch-friendly tap targets

## Deployment

The site deploys automatically via GitHub Pages when changes are pushed to the `main` branch.

To test locally, open any HTML file directly in a browser or use a local server:

```bash
python3 -m http.server 8000
# Then visit http://localhost:8000
```

## Browser Support

Tested and supported in:
- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## Credits

- **Design:** [Chameleon Studios](https://www.chamstudios.com/)
- **Development:** Contextual Dynamics Lab
- **Hosting:** GitHub Pages
