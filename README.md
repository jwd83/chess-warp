# Chess Game

A complete Python chess game built with modern tools and clean architecture.

## Features

✅ **Complete Chess Implementation**
- Full chess rules with move validation
- Check, checkmate, and stalemate detection
- FEN parsing and board representation
- Standard Algebraic Notation (SAN) move history

✅ **Three AI Difficulty Levels**
- **Easy**: Random moves with 50-70% blunder rate
- **Medium**: Shallow minimax (1-2 ply) with 20-30% mistake rate  
- **Hard**: Full minimax evaluation with no intentional errors

✅ **Modern UI with pygame-ce**
- Interactive chessboard with coordinates
- Piece highlighting and legal move visualization
- Clean menu system with difficulty selection
- Real-time move history display

✅ **Game Modes**
- Player vs Player (local)
- Player vs AI (with selectable difficulty)

✅ **Advanced Features**
- Asynchronous AI computation (non-blocking UI)
- Undo functionality (smart undo for PvP/PvAI)
- Game restart and menu navigation
- Comprehensive error handling

## Quick Start

### Prerequisites
- Python 3.13+ (recommended)
- [uv](https://docs.astral.sh/uv/) package manager

### Installation & Running

```bash
# Clone or download the project
cd chess-warp

# Install dependencies (first time only)
uv sync

# Run the game
uv run main.py
```

## Project Structure

```
chess-warp/
├── main.py          # Main application and game controller
├── game.py          # Core chess logic using python-chess
├── ai.py            # AI system with multiple difficulty levels
├── ui.py            # pygame-ce user interface
├── pyproject.toml   # Project configuration and dependencies
├── uv.lock          # Dependency lock file
└── README.md        # This file
```

## Architecture

This project follows a clean architecture pattern with clear separation of concerns:

### 🎮 **game.py** - Game Logic Layer
- Uses `python-chess` for move validation and game rules
- Handles game state (playing, check, checkmate, etc.)
- Manages move history and undo functionality
- **Easy to swap**: Replace `python-chess` with any other chess library by implementing the same interface

### 🤖 **ai.py** - AI System
- **Easy AI**: Biased random selection favoring poor moves
- **Medium AI**: Minimax with limited depth + occasional mistakes
- **Hard AI**: Full minimax with proper evaluation function
- **Async processing**: All calculations run on separate threads
- **Easy to swap**: Replace minimax with any other AI algorithm while maintaining the same callback interface

### 🖥️ **ui.py** - User Interface
- Built with `pygame-ce` for modern graphics support
- Responsive design with hover effects
- State-based rendering (menu, playing, game over)
- **Easy to swap**: Replace with any other UI framework by implementing the same callback system

### 🎯 **main.py** - Application Controller
- Coordinates between UI, game logic, and AI
- Handles user input and game flow
- Manages application lifecycle

## How to Customize

### Swapping the Chess Backend

To replace `python-chess` with another library:

1. Update the `GameLogic` class in `game.py`
2. Implement the same public methods with your chosen library
3. The rest of the application will work unchanged

### Swapping the AI Engine

To replace the minimax AI:

1. Update the `ChessAI` class in `ai.py`
2. Maintain the same async callback interface (`get_best_move_async`)
3. Implement your AI algorithm in `_calculate_best_move`

### Swapping the UI Framework

To replace pygame-ce:

1. Update the `ChessUI` class in `ui.py`
2. Maintain the same callback interface (`set_callbacks`)
3. Implement the same rendering methods with your chosen framework

## AI Difficulty Scaling Explained

### 🟢 Easy AI (50-70% blunder rate)
- Randomly selects from legal moves
- Actively seeks "blunder moves" that lose material or create weaknesses
- Provides a fun, casual experience for beginners

### 🟡 Medium AI (20-30% mistake rate)
- Uses minimax algorithm with 1-2 ply search depth
- Calculates best moves but occasionally ignores them
- Provides moderate challenge while still being beatable

### 🔴 Hard AI (0% intentional mistakes)
- Full minimax with alpha-beta pruning
- 4-ply search depth with position evaluation
- Considers material value, piece positioning, and king safety
- Provides a challenging but fair opponent

## Controls

- **Click** squares to select pieces and make moves
- **Undo** button: Undoes last move(s)
- **Restart** button: Starts a new game
- **Menu** button: Returns to main menu
- **Window close** or **Escape**: Quit game

## Dependencies

- **uv**: Modern Python package manager
- **pygame-ce**: Community edition of pygame for graphics
- **python-chess**: Comprehensive chess library for rules and validation

## Development

The codebase is extensively documented with:
- Comprehensive docstrings for all classes and methods
- Inline comments explaining complex logic
- Type hints throughout for better IDE support
- Clean separation of concerns for easy maintenance

## License

This project is open source. Feel free to modify and distribute as needed.

---

**Enjoy playing chess! 🏆♟️**
