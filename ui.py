"""
Chess Game UI Layer using pygame-ce

This module handles all graphical user interface components:
- Chessboard rendering with coordinates
- Piece sprites and animations
- Move highlighting (selected pieces and legal moves)
- Game mode and difficulty selection
- UI controls (undo, restart, move history display)
- Menu system and game state display

The UI is designed to be responsive and provides visual feedback for all
user interactions. It maintains clean separation from game logic.
"""

import pygame
import pygame.freetype
import chess
from typing import Optional, Tuple, List, Callable, Dict, Any
from enum import Enum
import os

from game import GameLogic, GameState, GameMode
from ai import AIDifficulty


class UIState(Enum):
    """UI state enumeration"""
    MAIN_MENU = "main_menu"
    DIFFICULTY_SELECTION = "difficulty_selection"
    PLAYING = "playing"
    GAME_OVER = "game_over"


class ChessUI:
    """
    Main UI class that handles all graphical elements and user interaction.
    
    Uses pygame-ce for rendering and provides a clean interface between
    the user and the game logic/AI systems.
    """
    
    def __init__(self, width: int = 1000, height: int = 700):
        """
        Initialize the chess UI.
        
        Args:
            width: Window width in pixels
            height: Window height in pixels
        """
        pygame.init()
        pygame.freetype.init()
        
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Chess Game")
        
        # Board dimensions and positioning
        self.board_size = min(height - 100, width - 300)  # Leave space for UI elements
        self.square_size = self.board_size // 8
        self.board_x = 50
        self.board_y = (height - self.board_size) // 2
        
        # UI panel dimensions
        self.panel_x = self.board_x + self.board_size + 20
        self.panel_width = width - self.panel_x - 20
        
        # Colors
        self.colors = {
            'light_square': (240, 217, 181),
            'dark_square': (181, 136, 99),
            'selected': (255, 255, 0),
            'legal_move': (0, 255, 0),
            'last_move': (255, 255, 0),
            'check': (255, 0, 0),
            'background': (50, 50, 50),
            'panel_bg': (80, 80, 80),
            'text': (255, 255, 255),
            'button': (100, 100, 100),
            'button_hover': (150, 150, 150)
        }
        
        # Fonts
        self.font_large = pygame.freetype.Font(None, 24)
        self.font_medium = pygame.freetype.Font(None, 18)
        self.font_small = pygame.freetype.Font(None, 14)
        
        # UI state
        self.ui_state = UIState.MAIN_MENU
        self.selected_square = None
        self.legal_moves = []
        self.last_move = None
        self.move_history_display = []
        self.scroll_offset = 0
        
        # Button tracking
        self.buttons = {}
        self.hovered_button = None
        
        # Load piece sprites (we'll create simple colored rectangles for now)
        self.piece_sprites = self._create_piece_sprites()
        
        # Callbacks
        self.on_square_click = None
        self.on_button_click = None
        
    def _create_piece_sprites(self) -> Dict[str, pygame.Surface]:
        """Create simple piece sprites (colored rectangles with text)"""
        sprites = {}
        piece_size = int(self.square_size * 0.8)
        
        pieces = {
            'K': ('♔', (255, 255, 255)), 'Q': ('♕', (255, 255, 255)), 'R': ('♖', (255, 255, 255)),
            'B': ('♗', (255, 255, 255)), 'N': ('♘', (255, 255, 255)), 'P': ('♙', (255, 255, 255)),
            'k': ('♚', (0, 0, 0)), 'q': ('♛', (0, 0, 0)), 'r': ('♜', (0, 0, 0)),
            'b': ('♝', (0, 0, 0)), 'n': ('♞', (0, 0, 0)), 'p': ('♟', (0, 0, 0))
        }
        
        for piece_char, (symbol, color) in pieces.items():
            sprite = pygame.Surface((piece_size, piece_size), pygame.SRCALPHA)
            # Create simple background circle
            pygame.draw.circle(sprite, (200, 200, 200) if color == (255, 255, 255) else (60, 60, 60),
                             (piece_size//2, piece_size//2), piece_size//2 - 2)
            
            # Add piece symbol
            font = pygame.freetype.Font(None, int(piece_size * 0.7))
            text_rect = font.get_rect(symbol)
            text_rect.center = (piece_size//2, piece_size//2)
            font.render_to(sprite, text_rect, symbol, color)
            
            sprites[piece_char] = sprite
            
        return sprites
        
    def set_callbacks(self, on_square_click: Callable[[int], None], 
                     on_button_click: Callable[[str], None]):
        """Set callback functions for user interactions"""
        self.on_square_click = on_square_click
        self.on_button_click = on_button_click
        
    def handle_event(self, event: pygame.event.Event):
        """Handle pygame events"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left click
                self._handle_left_click(event.pos)
        elif event.type == pygame.MOUSEMOTION:
            self._handle_mouse_move(event.pos)
            
    def _handle_left_click(self, pos: Tuple[int, int]):
        """Handle left mouse click"""
        # Check if click is on the board
        if self.ui_state == UIState.PLAYING:
            square = self._pos_to_square(pos)
            if square is not None and self.on_square_click:
                self.on_square_click(square)
                
        # Check if click is on a button
        clicked_button = self._get_button_at_pos(pos)
        if clicked_button and self.on_button_click:
            self.on_button_click(clicked_button)
            
    def _handle_mouse_move(self, pos: Tuple[int, int]):
        """Handle mouse movement for hover effects"""
        self.hovered_button = self._get_button_at_pos(pos)
        
    def _pos_to_square(self, pos: Tuple[int, int]) -> Optional[int]:
        """Convert mouse position to chess square index"""
        x, y = pos
        if (self.board_x <= x < self.board_x + self.board_size and
            self.board_y <= y < self.board_y + self.board_size):
            
            file = (x - self.board_x) // self.square_size
            rank = 7 - ((y - self.board_y) // self.square_size)  # Flip rank for chess notation
            
            if 0 <= file < 8 and 0 <= rank < 8:
                return rank * 8 + file
                
        return None
        
    def _get_button_at_pos(self, pos: Tuple[int, int]) -> Optional[str]:
        """Get button name at mouse position"""
        for button_name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                return button_name
        return None
        
    def update_game_state(self, game_logic: GameLogic, legal_moves: List[chess.Move],
                         selected_square: Optional[int] = None, last_move: Optional[chess.Move] = None):
        """Update UI with current game state"""
        self.selected_square = selected_square
        self.legal_moves = legal_moves
        self.last_move = last_move
        self.move_history_display = game_logic.get_move_history_san()
        
    def set_ui_state(self, state: UIState):
        """Set the current UI state"""
        self.ui_state = state
        
    def render(self, game_logic: Optional[GameLogic] = None, ai_thinking: bool = False):
        """Render the complete UI"""
        self.screen.fill(self.colors['background'])
        
        if self.ui_state == UIState.MAIN_MENU:
            self._render_main_menu()
        elif self.ui_state == UIState.DIFFICULTY_SELECTION:
            self._render_difficulty_selection()
        elif self.ui_state == UIState.PLAYING:
            if game_logic:
                self._render_game(game_logic, ai_thinking)
        elif self.ui_state == UIState.GAME_OVER:
            if game_logic:
                self._render_game_over(game_logic)
                
        pygame.display.flip()
        
    def _render_main_menu(self):
        """Render the main menu"""
        self.buttons.clear()
        
        # Title
        title_rect = self.font_large.get_rect("Chess Game")
        title_rect.centerx = self.width // 2
        title_rect.y = 100
        self.font_large.render_to(self.screen, title_rect, "Chess Game", self.colors['text'])
        
        # Menu buttons
        button_width = 200
        button_height = 50
        button_x = (self.width - button_width) // 2
        start_y = 200
        
        buttons = [
            ("player_vs_player", "Player vs Player"),
            ("player_vs_ai", "Player vs AI"),
            ("quit", "Quit")
        ]
        
        for i, (button_id, button_text) in enumerate(buttons):
            button_y = start_y + i * (button_height + 20)
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            
            color = (self.colors['button_hover'] if self.hovered_button == button_id 
                    else self.colors['button'])
            
            pygame.draw.rect(self.screen, color, button_rect)
            pygame.draw.rect(self.screen, self.colors['text'], button_rect, 2)
            
            text_rect = self.font_medium.get_rect(button_text)
            text_rect.center = button_rect.center
            self.font_medium.render_to(self.screen, text_rect, button_text, self.colors['text'])
            
            self.buttons[button_id] = button_rect
            
    def _render_difficulty_selection(self):
        """Render difficulty selection screen"""
        self.buttons.clear()
        
        # Title
        title_rect = self.font_large.get_rect("Select AI Difficulty")
        title_rect.centerx = self.width // 2
        title_rect.y = 100
        self.font_large.render_to(self.screen, title_rect, "Select AI Difficulty", self.colors['text'])
        
        # Difficulty descriptions
        descriptions = [
            ("Easy", "Random moves with frequent blunders"),
            ("Medium", "Basic strategy with occasional mistakes"),
            ("Hard", "Strong play with full evaluation")
        ]
        
        button_width = 250
        button_height = 80
        button_x = (self.width - button_width) // 2
        start_y = 180
        
        for i, (difficulty, desc) in enumerate(descriptions):
            button_y = start_y + i * (button_height + 30)
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            
            button_id = f"difficulty_{difficulty.lower()}"
            color = (self.colors['button_hover'] if self.hovered_button == button_id 
                    else self.colors['button'])
            
            pygame.draw.rect(self.screen, color, button_rect)
            pygame.draw.rect(self.screen, self.colors['text'], button_rect, 2)
            
            # Difficulty name
            title_rect = self.font_medium.get_rect(difficulty)
            title_rect.centerx = button_rect.centerx
            title_rect.y = button_rect.y + 15
            self.font_medium.render_to(self.screen, title_rect, difficulty, self.colors['text'])
            
            # Description
            desc_rect = self.font_small.get_rect(desc)
            desc_rect.centerx = button_rect.centerx
            desc_rect.y = button_rect.y + 45
            self.font_small.render_to(self.screen, desc_rect, desc, self.colors['text'])
            
            self.buttons[button_id] = button_rect
        
        # Back button
        back_rect = pygame.Rect(50, self.height - 80, 100, 40)
        color = (self.colors['button_hover'] if self.hovered_button == "back" 
                else self.colors['button'])
        pygame.draw.rect(self.screen, color, back_rect)
        pygame.draw.rect(self.screen, self.colors['text'], back_rect, 2)
        
        text_rect = self.font_small.get_rect("Back")
        text_rect.center = back_rect.center
        self.font_small.render_to(self.screen, text_rect, "Back", self.colors['text'])
        self.buttons["back"] = back_rect
        
    def _render_game(self, game_logic: GameLogic, ai_thinking: bool = False):
        """Render the main game interface"""
        self._render_board(game_logic)
        self._render_side_panel(game_logic, ai_thinking)
        
    def _render_board(self, game_logic: GameLogic):
        """Render the chess board with pieces and highlights"""
        # Draw squares
        for rank in range(8):
            for file in range(8):
                square = rank * 8 + file
                x = self.board_x + file * self.square_size
                y = self.board_y + (7 - rank) * self.square_size  # Flip for display
                
                # Square color
                is_light = (rank + file) % 2 == 0
                base_color = self.colors['light_square'] if is_light else self.colors['dark_square']
                
                # Highlight selected square
                if square == self.selected_square:
                    color = self.colors['selected']
                # Highlight last move
                elif (self.last_move and 
                      (square == self.last_move.from_square or square == self.last_move.to_square)):
                    color = self.colors['last_move']
                # Highlight if king is in check
                elif (game_logic.get_game_state() == GameState.CHECK and 
                      game_logic.get_piece_at(square) and 
                      game_logic.get_piece_at(square).piece_type == chess.KING and 
                      game_logic.get_piece_at(square).color == game_logic.get_current_player()):
                    color = self.colors['check']
                else:
                    color = base_color
                    
                pygame.draw.rect(self.screen, color, (x, y, self.square_size, self.square_size))
                
                # Highlight legal move destinations
                if any(move.to_square == square for move in self.legal_moves):
                    pygame.draw.circle(self.screen, self.colors['legal_move'], 
                                     (x + self.square_size//2, y + self.square_size//2), 10)
                
        # Draw board border and coordinates
        pygame.draw.rect(self.screen, self.colors['text'], 
                        (self.board_x - 2, self.board_y - 2, 
                         self.board_size + 4, self.board_size + 4), 2)
        
        # Draw coordinates
        for i in range(8):
            # File labels (a-h)
            file_letter = chr(ord('a') + i)
            x = self.board_x + i * self.square_size + self.square_size//2
            y = self.board_y + self.board_size + 10
            text_rect = self.font_small.get_rect(file_letter)
            text_rect.centerx = x
            text_rect.y = y
            self.font_small.render_to(self.screen, text_rect, file_letter, self.colors['text'])
            
            # Rank labels (1-8)
            rank_number = str(i + 1)
            x = self.board_x - 20
            y = self.board_y + (7 - i) * self.square_size + self.square_size//2
            text_rect = self.font_small.get_rect(rank_number)
            text_rect.centerx = x
            text_rect.centery = y
            self.font_small.render_to(self.screen, text_rect, rank_number, self.colors['text'])
        
        # Draw pieces
        for square in range(64):
            piece = game_logic.get_piece_at(square)
            if piece:
                file = square % 8
                rank = square // 8
                x = self.board_x + file * self.square_size
                y = self.board_y + (7 - rank) * self.square_size
                
                piece_char = piece.symbol()
                if piece_char in self.piece_sprites:
                    sprite = self.piece_sprites[piece_char]
                    sprite_rect = sprite.get_rect()
                    sprite_rect.center = (x + self.square_size//2, y + self.square_size//2)
                    self.screen.blit(sprite, sprite_rect)
                    
    def _render_side_panel(self, game_logic: GameLogic, ai_thinking: bool = False):
        """Render the side panel with game info and controls"""
        self.buttons.clear()
        
        # Panel background
        panel_rect = pygame.Rect(self.panel_x, 50, self.panel_width, self.height - 100)
        pygame.draw.rect(self.screen, self.colors['panel_bg'], panel_rect)
        pygame.draw.rect(self.screen, self.colors['text'], panel_rect, 2)
        
        current_y = 70
        
        # Game status
        game_state = game_logic.get_game_state()
        current_player = "White" if game_logic.get_current_player() else "Black"
        
        if game_state == GameState.PLAYING:
            status_text = f"{current_player} to move"
            if ai_thinking:
                status_text += " (AI thinking...)"
        elif game_state == GameState.CHECK:
            status_text = f"{current_player} in check"
        elif game_state == GameState.CHECKMATE:
            winner = game_logic.get_winner()
            winner_name = "White" if winner else "Black"
            status_text = f"Checkmate! {winner_name} wins"
        elif game_state == GameState.STALEMATE:
            status_text = "Stalemate - Draw"
        elif game_state == GameState.DRAW:
            status_text = "Draw"
        else:
            status_text = "Game Over"
            
        text_rect = self.font_medium.get_rect(status_text)
        text_rect.x = self.panel_x + 10
        text_rect.y = current_y
        self.font_medium.render_to(self.screen, text_rect, status_text, self.colors['text'])
        current_y += 40
        
        # Control buttons
        button_width = 80
        button_height = 30
        button_spacing = 10
        
        buttons = ["undo", "restart", "menu"]
        for i, button_id in enumerate(buttons):
            button_x = self.panel_x + 10 + i * (button_width + button_spacing)
            button_y = current_y
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            
            color = (self.colors['button_hover'] if self.hovered_button == button_id 
                    else self.colors['button'])
            pygame.draw.rect(self.screen, color, button_rect)
            pygame.draw.rect(self.screen, self.colors['text'], button_rect, 2)
            
            text_rect = self.font_small.get_rect(button_id.title())
            text_rect.center = button_rect.center
            self.font_small.render_to(self.screen, text_rect, button_id.title(), self.colors['text'])
            
            self.buttons[button_id] = button_rect
            
        current_y += button_height + 30
        
        # Move history
        history_title_rect = self.font_medium.get_rect("Move History")
        history_title_rect.x = self.panel_x + 10
        history_title_rect.y = current_y
        self.font_medium.render_to(self.screen, history_title_rect, "Move History", self.colors['text'])
        current_y += 30
        
        # History display area
        history_area = pygame.Rect(self.panel_x + 10, current_y, self.panel_width - 20, 200)
        pygame.draw.rect(self.screen, (40, 40, 40), history_area)
        pygame.draw.rect(self.screen, self.colors['text'], history_area, 1)
        
        # Display move history
        history_y = current_y + 5
        move_pairs = []
        moves = self.move_history_display
        
        for i in range(0, len(moves), 2):
            white_move = moves[i] if i < len(moves) else ""
            black_move = moves[i + 1] if i + 1 < len(moves) else ""
            move_pairs.append((i // 2 + 1, white_move, black_move))
            
        for move_num, white_move, black_move in move_pairs[-10:]:  # Show last 10 moves
            move_text = f"{move_num}. {white_move} {black_move}"
            if history_y < current_y + 190:  # Stay within history area
                text_rect = self.font_small.get_rect(move_text)
                text_rect.x = self.panel_x + 15
                text_rect.y = history_y
                self.font_small.render_to(self.screen, text_rect, move_text, self.colors['text'])
                history_y += 18
                
    def _render_game_over(self, game_logic: GameLogic):
        """Render game over screen"""
        self._render_game(game_logic)  # Show final position
        
        # Game over overlay
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(128)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))
        
        # Game over text
        game_state = game_logic.get_game_state()
        if game_state == GameState.CHECKMATE:
            winner = game_logic.get_winner()
            winner_name = "White" if winner else "Black"
            game_over_text = f"Game Over - {winner_name} Wins!"
        else:
            game_over_text = "Game Over - Draw"
            
        text_rect = self.font_large.get_rect(game_over_text)
        text_rect.centerx = self.width // 2
        text_rect.y = self.height // 2 - 50
        self.font_large.render_to(self.screen, text_rect, game_over_text, self.colors['text'])
        
        # Buttons
        button_width = 120
        button_height = 40
        button_y = self.height // 2 + 20
        
        restart_x = self.width // 2 - button_width - 10
        menu_x = self.width // 2 + 10
        
        restart_rect = pygame.Rect(restart_x, button_y, button_width, button_height)
        menu_rect = pygame.Rect(menu_x, button_y, button_width, button_height)
        
        # Restart button
        color = (self.colors['button_hover'] if self.hovered_button == "restart" 
                else self.colors['button'])
        pygame.draw.rect(self.screen, color, restart_rect)
        pygame.draw.rect(self.screen, self.colors['text'], restart_rect, 2)
        
        restart_text_rect = self.font_medium.get_rect("New Game")
        restart_text_rect.center = restart_rect.center
        self.font_medium.render_to(self.screen, restart_text_rect, "New Game", self.colors['text'])
        
        # Menu button
        color = (self.colors['button_hover'] if self.hovered_button == "menu" 
                else self.colors['button'])
        pygame.draw.rect(self.screen, color, menu_rect)
        pygame.draw.rect(self.screen, self.colors['text'], menu_rect, 2)
        
        menu_text_rect = self.font_medium.get_rect("Main Menu")
        menu_text_rect.center = menu_rect.center
        self.font_medium.render_to(self.screen, menu_text_rect, "Main Menu", self.colors['text'])
        
        self.buttons["restart"] = restart_rect
        self.buttons["menu"] = menu_rect
        
    def cleanup(self):
        """Clean up pygame resources"""
        pygame.quit()
