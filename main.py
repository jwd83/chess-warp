"""
Main Chess Game Application

This is the main entry point that integrates all components:
- GameLogic: Core chess rules and game state management
- ChessAI: AI system with multiple difficulty levels
- ChessUI: pygame-ce based user interface

The application maintains clean separation between these components,
making it easy to swap out individual parts (e.g., different AI engines
or UI frameworks) without affecting the others.
"""

import pygame
import chess
import sys
from typing import Optional

from game import GameLogic, GameMode, GameState
from ai import ChessAI, AIDifficulty
from ui import ChessUI, UIState


class ChessGame:
    """
    Main game controller that coordinates between UI, game logic, and AI.
    
    This class handles:
    - Game flow and state transitions
    - User input processing
    - AI move coordination
    - UI updates
    """
    
    def __init__(self):
        """Initialize the chess game application"""
        self.game_logic = GameLogic()
        self.ai = ChessAI()
        self.ui = ChessUI()
        
        # Game state
        self.selected_square = None
        self.legal_moves_from_selected = []
        self.last_move = None
        self.ai_difficulty = AIDifficulty.MEDIUM
        
        # Set up UI callbacks
        self.ui.set_callbacks(
            on_square_click=self._handle_square_click,
            on_button_click=self._handle_button_click
        )
        
        # Game running flag
        self.running = True
        self.clock = pygame.time.Clock()
        
    def _handle_square_click(self, square: int):
        """
        Handle chess board square clicks.
        
        Args:
            square: The clicked square index (0-63)
        """
        if self.ui.ui_state != UIState.PLAYING:
            return
            
        if self.game_logic.is_game_over():
            return
            
        # If AI is thinking, ignore clicks
        if (self.game_logic.game_mode == GameMode.PLAYER_VS_AI and 
            self.ai.is_thinking()):
            return
            
        piece = self.game_logic.get_piece_at(square)
        current_player = self.game_logic.get_current_player()
        
        # If no square is selected
        if self.selected_square is None:
            # Select square if it has a piece of the current player
            if piece and piece.color == current_player:
                self.selected_square = square
                self.legal_moves_from_selected = self.game_logic.get_legal_moves(square)
            return
            
        # If same square clicked, deselect
        if square == self.selected_square:
            self.selected_square = None
            self.legal_moves_from_selected = []
            return
            
        # If clicking on own piece, select new piece
        if piece and piece.color == current_player:
            self.selected_square = square
            self.legal_moves_from_selected = self.game_logic.get_legal_moves(square)
            return
            
        # Try to make a move
        move_made = self.game_logic.make_move_from_squares(self.selected_square, square)
        
        if move_made:
            # Get the last move for highlighting
            if self.game_logic.move_history:
                self.last_move = self.game_logic.move_history[-1][1]
                
            # Clear selection
            self.selected_square = None
            self.legal_moves_from_selected = []
            
            # Check if game is over
            if self.game_logic.is_game_over():
                self.ui.set_ui_state(UIState.GAME_OVER)
            # If playing against AI and it's AI's turn, request AI move
            elif (self.game_logic.game_mode == GameMode.PLAYER_VS_AI and 
                  self.game_logic.get_current_player() != chess.WHITE):
                self._request_ai_move()
                
    def _handle_button_click(self, button: str):
        """
        Handle UI button clicks.
        
        Args:
            button: Button identifier string
        """
        if button == "quit":
            self.running = False
            
        elif button == "player_vs_player":
            self.game_logic.set_game_mode(GameMode.PLAYER_VS_PLAYER)
            self._start_new_game()
            
        elif button == "player_vs_ai":
            self.game_logic.set_game_mode(GameMode.PLAYER_VS_AI)
            self.ui.set_ui_state(UIState.DIFFICULTY_SELECTION)
            
        elif button.startswith("difficulty_"):
            difficulty_name = button.replace("difficulty_", "")
            if difficulty_name == "easy":
                self.ai_difficulty = AIDifficulty.EASY
            elif difficulty_name == "medium":
                self.ai_difficulty = AIDifficulty.MEDIUM
            elif difficulty_name == "hard":
                self.ai_difficulty = AIDifficulty.HARD
                
            self.ai.set_difficulty(self.ai_difficulty)
            self._start_new_game()
            
        elif button == "back":
            self.ui.set_ui_state(UIState.MAIN_MENU)
            
        elif button == "undo":
            self._handle_undo()
            
        elif button == "restart":
            self._start_new_game()
            
        elif button == "menu":
            self.ai.cancel_current_calculation()
            self.ui.set_ui_state(UIState.MAIN_MENU)
            
    def _start_new_game(self):
        """Start a new chess game"""
        self.game_logic.reset_game()
        self.selected_square = None
        self.legal_moves_from_selected = []
        self.last_move = None
        self.ai.cancel_current_calculation()
        self.ui.set_ui_state(UIState.PLAYING)
        
    def _handle_undo(self):
        """Handle undo button press"""
        if self.game_logic.game_mode == GameMode.PLAYER_VS_PLAYER:
            # In PvP, undo one move
            self.game_logic.undo_move()
        else:
            # In PvAI, undo two moves (player + AI) to get back to player's turn
            self.ai.cancel_current_calculation()
            self.game_logic.undo_move()  # Undo AI move
            self.game_logic.undo_move()  # Undo player move
            
        # Clear selection and update last move
        self.selected_square = None
        self.legal_moves_from_selected = []
        
        if self.game_logic.move_history:
            self.last_move = self.game_logic.move_history[-1][1]
        else:
            self.last_move = None
            
        # If game was over, return to playing state
        if self.ui.ui_state == UIState.GAME_OVER:
            self.ui.set_ui_state(UIState.PLAYING)
            
    def _request_ai_move(self):
        """Request an AI move asynchronously"""
        board_copy = self.game_logic.get_board_copy()
        self.ai.get_best_move_async(board_copy, self._on_ai_move_ready)
        
    def _on_ai_move_ready(self, move: Optional[chess.Move]):
        """
        Callback when AI move is ready.
        
        Args:
            move: The AI's chosen move, or None if calculation was cancelled
        """
        if move and not self.game_logic.is_game_over():
            # Make the AI move
            move_made = self.game_logic.make_move(move)
            
            if move_made:
                self.last_move = move
                
                # Check if game is over after AI move
                if self.game_logic.is_game_over():
                    self.ui.set_ui_state(UIState.GAME_OVER)
                    
    def _update_ui(self):
        """Update the UI with current game state"""
        if self.ui.ui_state == UIState.PLAYING:
            self.ui.update_game_state(
                self.game_logic,
                self.legal_moves_from_selected,
                self.selected_square,
                self.last_move
            )
            
        ai_thinking = (self.game_logic.game_mode == GameMode.PLAYER_VS_AI and 
                      self.ai.is_thinking())
                      
        self.ui.render(self.game_logic, ai_thinking)
        
    def run(self):
        """
        Main game loop.
        
        Handles events, updates game state, and renders the UI.
        """
        print("Starting Chess Game...")
        print("Controls:")
        print("- Click squares to select and move pieces")
        print("- Use buttons for undo, restart, and menu navigation")
        print("- Enjoy!")
        
        while self.running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.ui.handle_event(event)
                    
            # Update and render
            self._update_ui()
            self.clock.tick(60)  # 60 FPS
            
        # Cleanup
        self.ai.shutdown()
        self.ui.cleanup()
        print("Chess Game ended. Thanks for playing!")


def main():
    """
    Main entry point for the chess game application.
    
    Initializes and runs the chess game with error handling.
    """
    try:
        game = ChessGame()
        game.run()
    except KeyboardInterrupt:
        print("\nGame interrupted by user")
    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()
    finally:
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
