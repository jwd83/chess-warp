"""
Chess Game Logic Layer

This module handles the core game logic using python-chess library for:
- Move validation and legal move generation
- FEN parsing and board representation
- Game state management (checkmate, stalemate, draws)
- Move history and undo functionality
- Player vs Player mode support

The GameLogic class provides a clean interface that can easily swap out
the chess backend by replacing python-chess with another library while
maintaining the same API.
"""

import chess
import chess.engine
from typing import List, Optional, Tuple, Dict, Any
from enum import Enum


class GameMode(Enum):
    """Game mode enumeration"""
    PLAYER_VS_PLAYER = "pvp"
    PLAYER_VS_AI = "pva"


class GameState(Enum):
    """Current game state enumeration"""
    PLAYING = "playing"
    CHECK = "check"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    DRAW = "draw"


class GameLogic:
    """
    Main game logic class that manages chess game state and rules.
    
    This class uses python-chess as the backend, but is designed so that
    the backend can be easily swapped by implementing the same interface
    with a different chess library.
    """
    
    def __init__(self):
        """Initialize a new chess game"""
        self.board = chess.Board()
        self.move_history = []
        self.game_mode = GameMode.PLAYER_VS_PLAYER
        self.current_player = chess.WHITE
        
    def reset_game(self):
        """Reset the game to initial state"""
        self.board.reset()
        self.move_history.clear()
        self.current_player = chess.WHITE
        
    def set_game_mode(self, mode: GameMode):
        """Set the current game mode"""
        self.game_mode = mode
        
    def get_legal_moves(self, from_square: Optional[int] = None) -> List[chess.Move]:
        """
        Get all legal moves for the current position.
        
        Args:
            from_square: If specified, only return moves from this square
            
        Returns:
            List of legal moves
        """
        legal_moves = list(self.board.legal_moves)
        
        if from_square is not None:
            legal_moves = [move for move in legal_moves if move.from_square == from_square]
            
        return legal_moves
        
    def make_move(self, move: chess.Move) -> bool:
        """
        Attempt to make a move on the board.
        
        Args:
            move: The move to make
            
        Returns:
            True if move was legal and made, False otherwise
        """
        if move in self.board.legal_moves:
            self.move_history.append((self.board.copy(), move))
            self.board.push(move)
            self.current_player = not self.current_player
            return True
        return False
        
    def make_move_from_squares(self, from_square: int, to_square: int, 
                              promotion: Optional[int] = None) -> bool:
        """
        Make a move using from/to square notation.
        
        Args:
            from_square: Source square (0-63)
            to_square: Destination square (0-63)
            promotion: Promotion piece type (for pawn promotion)
            
        Returns:
            True if move was legal and made, False otherwise
        """
        try:
            move = chess.Move(from_square, to_square, promotion)
            return self.make_move(move)
        except ValueError:
            return False
            
    def undo_move(self) -> bool:
        """
        Undo the last move.
        
        Returns:
            True if move was undone, False if no moves to undo
        """
        if self.move_history:
            last_board, last_move = self.move_history.pop()
            self.board = last_board
            self.current_player = not self.current_player
            return True
        return False
        
    def get_game_state(self) -> GameState:
        """
        Get the current game state.
        
        Returns:
            Current GameState
        """
        if self.board.is_checkmate():
            return GameState.CHECKMATE
        elif self.board.is_stalemate():
            return GameState.STALEMATE
        elif self.board.is_insufficient_material() or \
             self.board.is_seventyfive_moves() or \
             self.board.is_fivefold_repetition():
            return GameState.DRAW
        elif self.board.is_check():
            return GameState.CHECK
        else:
            return GameState.PLAYING
            
    def get_winner(self) -> Optional[bool]:
        """
        Get the winner of the game.
        
        Returns:
            True if white wins, False if black wins, None if draw/ongoing
        """
        if self.get_game_state() == GameState.CHECKMATE:
            return not self.current_player  # Winner is opposite of current player
        return None
        
    def get_board_fen(self) -> str:
        """Get the current board position in FEN notation"""
        return self.board.fen()
        
    def set_board_fen(self, fen: str) -> bool:
        """
        Set the board position from FEN notation.
        
        Args:
            fen: FEN string
            
        Returns:
            True if FEN was valid and set, False otherwise
        """
        try:
            self.board.set_fen(fen)
            self.move_history.clear()
            self.current_player = self.board.turn
            return True
        except ValueError:
            return False
            
    def get_piece_at(self, square: int) -> Optional[chess.Piece]:
        """Get the piece at a specific square"""
        return self.board.piece_at(square)
        
    def get_current_player(self) -> bool:
        """Get the current player (True for white, False for black)"""
        return self.current_player
        
    def get_move_history_san(self) -> List[str]:
        """Get move history in Standard Algebraic Notation"""
        temp_board = chess.Board()
        move_history_san = []
        
        for board_state, move in self.move_history:
            move_history_san.append(temp_board.san(move))
            temp_board.push(move)
            
        return move_history_san
        
    def get_board_copy(self) -> chess.Board:
        """Get a copy of the current board state"""
        return self.board.copy()
        
    def is_game_over(self) -> bool:
        """Check if the game is over"""
        return self.get_game_state() in [GameState.CHECKMATE, GameState.STALEMATE, GameState.DRAW]


# Utility functions for square conversion
def square_to_coords(square: int) -> Tuple[int, int]:
    """Convert chess square index to (file, rank) coordinates"""
    return (square % 8, square // 8)


def coords_to_square(file: int, rank: int) -> int:
    """Convert (file, rank) coordinates to chess square index"""
    return rank * 8 + file


def square_name(square: int) -> str:
    """Get the algebraic name of a square (e.g., 'e4')"""
    return chess.square_name(square)