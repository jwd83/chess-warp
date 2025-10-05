"""
Chess AI System with Multiple Difficulty Levels

This module implements a chess AI with three difficulty levels:
- Easy: Plays mostly random moves with frequent blunders (50-70% poor moves)
- Medium: Uses shallow lookahead (1-2 ply) with occasional mistakes (20-30% poor moves)  
- Hard: Uses proper minimax evaluation with no intentional blunders

The AI system is designed to be easily swappable - you can replace the evaluation
function or search algorithm while maintaining the same interface. All AI computations
run on separate threads to prevent UI freezing.

AI Difficulty Scaling Explanation:
- Easy: Randomly selects from legal moves, with bias toward poor moves
- Medium: Uses minimax with limited depth, occasionally ignores best move
- Hard: Uses full minimax with proper evaluation function
"""

import chess
import chess.engine
import random
import threading
import time
from typing import Optional, Callable, List, Tuple
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, Future


class AIDifficulty(Enum):
    """AI difficulty levels"""
    EASY = "easy"
    MEDIUM = "medium"  
    HARD = "hard"


class ChessAI:
    """
    Chess AI with configurable difficulty levels.
    
    The AI uses different strategies based on difficulty:
    - Easy: Random moves with blunder bias
    - Medium: Shallow minimax with occasional mistakes
    - Hard: Full minimax evaluation
    
    All move calculations run in background threads to keep UI responsive.
    """
    
    def __init__(self, difficulty: AIDifficulty = AIDifficulty.MEDIUM):
        """
        Initialize the AI with specified difficulty.
        
        Args:
            difficulty: The AI difficulty level
        """
        self.difficulty = difficulty
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.thinking = False
        self.current_calculation = None
        
        # Difficulty-specific parameters
        self.easy_blunder_chance = 0.6  # 60% chance to make poor move
        self.medium_blunder_chance = 0.25  # 25% chance to make poor move
        self.medium_depth = 2  # Shallow search depth
        self.hard_depth = 4  # Deeper search depth
        
    def set_difficulty(self, difficulty: AIDifficulty):
        """Change AI difficulty level"""
        self.difficulty = difficulty
        
    def get_best_move_async(self, board: chess.Board, callback: Callable[[Optional[chess.Move]], None]):
        """
        Get the best move asynchronously.
        
        Args:
            board: Current chess board state
            callback: Function to call with the result move (or None if cancelled)
        """
        if self.thinking:
            self.cancel_current_calculation()
            
        self.thinking = True
        
        def calculate_and_callback():
            try:
                move = self._calculate_best_move(board.copy())
                if self.thinking:  # Check if not cancelled
                    callback(move)
            except Exception as e:
                print(f"AI calculation error: {e}")
                callback(None)
            finally:
                self.thinking = False
                
        self.current_calculation = self.executor.submit(calculate_and_callback)
        
    def cancel_current_calculation(self):
        """Cancel any ongoing move calculation"""
        if self.current_calculation:
            self.thinking = False
            self.current_calculation.cancel()
            
    def _calculate_best_move(self, board: chess.Board) -> Optional[chess.Move]:
        """
        Calculate the best move based on current difficulty.
        
        Args:
            board: Chess board to analyze
            
        Returns:
            Best move according to current difficulty settings
        """
        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return None
            
        if self.difficulty == AIDifficulty.EASY:
            return self._get_easy_move(board, legal_moves)
        elif self.difficulty == AIDifficulty.MEDIUM:
            return self._get_medium_move(board, legal_moves)
        else:  # HARD
            return self._get_hard_move(board, legal_moves)
            
    def _get_easy_move(self, board: chess.Board, legal_moves: List[chess.Move]) -> chess.Move:
        """
        Easy AI: Mostly random moves with frequent blunders.
        
        50-70% chance to make a poor move, otherwise random from all legal moves.
        """
        if random.random() < self.easy_blunder_chance:
            # Intentionally make a poor move
            bad_moves = self._find_blunder_moves(board, legal_moves)
            if bad_moves:
                return random.choice(bad_moves)
                
        # Otherwise, just pick randomly
        return random.choice(legal_moves)
        
    def _get_medium_move(self, board: chess.Board, legal_moves: List[chess.Move]) -> chess.Move:
        """
        Medium AI: Shallow lookahead with occasional mistakes.
        
        Uses minimax with limited depth, but has 20-30% chance to ignore the best move.
        """
        # Calculate best move using shallow search
        best_move, _ = self._minimax(board, self.medium_depth, True, float('-inf'), float('inf'))
        
        # Sometimes ignore the best move and play suboptimally  
        if random.random() < self.medium_blunder_chance:
            # Remove the best move and pick from remaining moves
            suboptimal_moves = [move for move in legal_moves if move != best_move]
            if suboptimal_moves:
                return random.choice(suboptimal_moves)
                
        return best_move if best_move else random.choice(legal_moves)
        
    def _get_hard_move(self, board: chess.Board, legal_moves: List[chess.Move]) -> chess.Move:
        """
        Hard AI: Full minimax evaluation with no intentional mistakes.
        
        Uses deeper search and proper evaluation function.
        """
        best_move, _ = self._minimax(board, self.hard_depth, True, float('-inf'), float('inf'))
        return best_move if best_move else random.choice(legal_moves)
        
    def _minimax(self, board: chess.Board, depth: int, maximizing: bool, 
                alpha: float, beta: float) -> Tuple[Optional[chess.Move], float]:
        """
        Minimax algorithm with alpha-beta pruning.
        
        Args:
            board: Current board position
            depth: Search depth remaining
            maximizing: True if maximizing player's turn
            alpha: Alpha value for pruning
            beta: Beta value for pruning
            
        Returns:
            Tuple of (best_move, evaluation_score)
        """
        # Check if calculation was cancelled
        if not self.thinking:
            return None, 0
            
        if depth == 0 or board.is_game_over():
            return None, self._evaluate_board(board)
            
        best_move = None
        legal_moves = list(board.legal_moves)
        
        if maximizing:
            max_eval = float('-inf')
            for move in legal_moves:
                if not self.thinking:  # Check for cancellation
                    break
                    
                board.push(move)
                _, eval_score = self._minimax(board, depth - 1, False, alpha, beta)
                board.pop()
                
                if eval_score > max_eval:
                    max_eval = eval_score
                    best_move = move
                    
                alpha = max(alpha, eval_score)
                if beta <= alpha:
                    break  # Alpha-beta pruning
                    
            return best_move, max_eval
        else:
            min_eval = float('inf')
            for move in legal_moves:
                if not self.thinking:  # Check for cancellation
                    break
                    
                board.push(move)
                _, eval_score = self._minimax(board, depth - 1, True, alpha, beta)
                board.pop()
                
                if eval_score < min_eval:
                    min_eval = eval_score
                    best_move = move
                    
                beta = min(beta, eval_score)
                if beta <= alpha:
                    break  # Alpha-beta pruning
                    
            return best_move, min_eval
            
    def _evaluate_board(self, board: chess.Board) -> float:
        """
        Evaluate the current board position.
        
        Args:
            board: Chess board to evaluate
            
        Returns:
            Evaluation score (positive favors white, negative favors black)
        """
        if board.is_checkmate():
            return 1000 if board.turn == chess.BLACK else -1000
        if board.is_stalemate() or board.is_insufficient_material():
            return 0
            
        # Material evaluation
        piece_values = {
            chess.PAWN: 1,
            chess.KNIGHT: 3,
            chess.BISHOP: 3,
            chess.ROOK: 5,
            chess.QUEEN: 9,
            chess.KING: 0
        }
        
        score = 0
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece:
                value = piece_values[piece.piece_type]
                score += value if piece.color == chess.WHITE else -value
                
        # Add positional bonuses
        score += self._evaluate_position(board)
        
        return score
        
    def _evaluate_position(self, board: chess.Board) -> float:
        """
        Evaluate positional factors.
        
        Args:
            board: Chess board to evaluate
            
        Returns:
            Positional evaluation score
        """
        score = 0
        
        # Center control bonus
        center_squares = [chess.D4, chess.D5, chess.E4, chess.E5]
        for square in center_squares:
            piece = board.piece_at(square)
            if piece:
                if piece.color == chess.WHITE:
                    score += 0.5
                else:
                    score -= 0.5
                    
        # King safety (simple version)
        white_king_square = board.king(chess.WHITE)
        black_king_square = board.king(chess.BLACK)
        
        # Penalize exposed kings
        if white_king_square and self._is_king_exposed(board, white_king_square, chess.WHITE):
            score -= 2
        if black_king_square and self._is_king_exposed(board, black_king_square, chess.BLACK):
            score += 2
            
        return score
        
    def _is_king_exposed(self, board: chess.Board, king_square: int, color: bool) -> bool:
        """Check if king is in a dangerous position"""
        # Simple check: king is exposed if it's not on back rank and has few defenders
        rank = chess.square_rank(king_square)
        back_rank = 0 if color == chess.WHITE else 7
        
        return abs(rank - back_rank) > 1
        
    def _find_blunder_moves(self, board: chess.Board, legal_moves: List[chess.Move]) -> List[chess.Move]:
        """
        Find moves that are likely to be blunders.
        
        Args:
            board: Current board position
            legal_moves: List of legal moves
            
        Returns:
            List of moves that are likely blunders
        """
        blunder_moves = []
        
        for move in legal_moves:
            board.push(move)
            
            # Check if move leads to material loss
            if board.is_check():
                blunder_moves.append(move)
            elif self._loses_material(board, move):
                blunder_moves.append(move)
            elif self._hangs_piece(board, move):
                blunder_moves.append(move)
                
            board.pop()
            
        return blunder_moves if blunder_moves else legal_moves[:3]  # Return some moves if no clear blunders
        
    def _loses_material(self, board: chess.Board, move: chess.Move) -> bool:
        """Check if a move loses material without compensation"""
        # Simple check: if the piece that moved can be captured
        to_square = move.to_square
        attackers = board.attackers(not board.turn, to_square)
        return len(attackers) > 0
        
    def _hangs_piece(self, board: chess.Board, move: chess.Move) -> bool:
        """Check if a move hangs a piece"""
        # Simple check: moved piece is attacked and not defended adequately
        to_square = move.to_square
        piece = board.piece_at(to_square)
        if not piece:
            return False
            
        attackers = board.attackers(not piece.color, to_square)
        defenders = board.attackers(piece.color, to_square)
        
        return len(attackers) > len(defenders)
        
    def is_thinking(self) -> bool:
        """Check if AI is currently calculating a move"""
        return self.thinking
        
    def shutdown(self):
        """Clean shutdown of AI system"""
        self.cancel_current_calculation()
        self.executor.shutdown(wait=True)