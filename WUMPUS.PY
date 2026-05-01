import tkinter as tk
from tkinter import messagebox
import random
import itertools

class ResolutionEngine:
    """Handles Propositional Logic and Resolution Refutation."""
    def __init__(self):
        self.kb = []  # List of clauses (each clause is a set of literals)

    def tell(self, clause):
        if clause not in self.kb:
            self.kb.append(set(clause))

    def resolve(self, c1, c2):
        """Standard Resolution rule: (A or B) and (-B or C) => (A or C)"""
        new_clauses = set()
        for lit in c1:
            negation = f"-{lit}" if not lit.startswith("-") else lit[1:]
            if negation in c2:
                # Create the resolvent by merging and removing the resolved literals
                res = (c1 | c2) - {lit, negation}
                new_clauses.add(frozenset(res))
        return new_clauses

    def ask_safe(self, cell_pos, hazard_type):
        """
        Prove cell is safe (Not Hazard) using Resolution Refutation.
        Goal: Prove KB |= -Hazard_cell
        Method: Add Hazard_cell to KB and look for contradiction (empty clause).
        """
        r, c = cell_pos
        literal = f"{hazard_type}{r}_{c}"
        
        # We want to prove ¬Literal. So we add Literal to the KB and seek a contradiction.
        clauses = [set(c) for c in self.kb]
        clauses.append({literal})
        
        steps = 0
        new = set()
        
        while True:
            n = len(clauses)
            pairs = list(itertools.combinations(range(n), 2))
            
            for (i, j) in pairs:
                steps += 1
                resolvents = self.resolve(clauses[i], clauses[j])
                
                if frozenset() in resolvents:
                    return True, steps  # Contradiction found! It is safe.
                
                for res in resolvents:
                    if set(res) not in clauses:
                        new.add(frozenset(res))
            
            if new.issubset(set(frozenset(c) for c in clauses)):
                return False, steps  # No new clauses, could not prove safety.
            
            for n_clause in new:
                clauses.append(set(n_clause))

class WumpusApp:
    def __init__(self, root, rows=4, cols=4):
        self.root = root
        self.root.title("AI Knowledge-Based Agent")
        self.rows = rows
        self.cols = cols
        
        self.engine = ResolutionEngine()
        self.inference_steps = 0
        self.agent_pos = (rows-1, 0)
        self.visited = {self.agent_pos}
        
        # Setup Hazards
        self.pits = set()
        while len(self.pits) < 3:
            p = (random.randint(0, rows-1), random.randint(0, cols-1))
            if p != self.agent_pos: self.pits.add(p)
            
        self.wumpus = (random.randint(0, rows-1), random.randint(0, cols-1))
        while self.wumpus == self.agent_pos or self.wumpus in self.pits:
            self.wumpus = (random.randint(0, rows-1), random.randint(0, cols-1))

        self.setup_ui()
        self.update_logic()

    def setup_ui(self):
        # Dashboard
        self.info_frame = tk.Frame(self.root, pady=10)
        self.info_frame.pack()
        
        self.step_label = tk.Label(self.info_frame, text=f"Inference Steps: {self.inference_steps}", font=('Arial', 12, 'bold'))
        self.step_label.pack(side=tk.LEFT, padx=20)
        
        self.percept_label = tk.Label(self.info_frame, text="Percepts: None", font=('Arial', 12))
        self.percept_label.pack(side=tk.LEFT)

        # Grid
        self.grid_frame = tk.Frame(self.root, bg="black", borderwidth=2)
        self.grid_frame.pack(padx=20, pady=20)
        
        self.buttons = {}
        for r in range(self.rows):
            for c in range(self.cols):
                btn = tk.Button(self.grid_frame, text="?", width=6, height=3, 
                                command=lambda r=r, c=c: self.move_to(r, c))
                btn.grid(row=r, column=c, padx=1, pady=1)
                self.buttons[(r, c)] = btn
        
        self.refresh_grid()

    def get_percepts(self, pos):
        r, c = pos
        percepts = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r+dr, c+dc
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                if (nr, nc) in self.pits: percepts.append("Breeze")
                if (nr, nc) == self.wumpus: percepts.append("Stench")
        return list(set(percepts))

    def update_logic(self):
        r, c = self.agent_pos
        percepts = self.get_percepts(self.agent_pos)
        self.percept_label.config(text=f"Percepts: {', '.join(percepts) if percepts else 'None'}")
        
        # Rule: No Breeze at (r,c) <=> No Pits in neighbors
        # Simplified for demo: If No Breeze, then all neighbors are -Pit
        adj = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            if 0 <= r+dr < self.rows and 0 <= c+dc < self.cols:
                adj.append((r+dr, c+dc))

        if "Breeze" not in percepts:
            for ar, ac in adj: self.engine.tell({f"-P{ar}_{ac}"})
        else:
            # Breeze means at least one neighbor has a Pit: (P1 or P2 or P3...)
            self.engine.tell({f"P{ar}_{ac}" for ar, ac in adj})

        if "Stench" not in percepts:
            for ar, ac in adj: self.engine.tell({f"-W{ar}_{ac}"})
        else:
            self.engine.tell({f"W{ar}_{ac}" for ar, ac in adj})

    def move_to(self, r, c):
        # Check if adjacent
        curr_r, curr_c = self.agent_pos
        if abs(curr_r - r) + abs(curr_c - c) != 1:
            return

        # Perform Inference before moving
        safe_pit, s1 = self.engine.ask_safe((r, c), "P")
        safe_wumpus, s2 = self.engine.ask_safe((r, c), "W")
        self.inference_steps += (s1 + s2)
        self.step_label.config(text=f"Inference Steps: {self.inference_steps}")

        if (r, c) in self.pits or (r, c) == self.wumpus:
            messagebox.showerror("Game Over", f"You hit a {'Pit' if (r, c) in self.pits else 'Wumpus'}!")
            self.root.destroy()
            return

        self.agent_pos = (r, c)
        self.visited.add((r, c))
        self.update_logic()
        self.refresh_grid()

    def refresh_grid(self):
        for pos, btn in self.buttons.items():
            r, c = pos
            if pos == self.agent_pos:
                btn.config(text="🤖", bg="white")
            elif pos in self.visited:
                btn.config(text="", bg="#90EE90") # Light Green
            else:
                # Use engine to check if we know it's a hazard
                is_pit, _ = self.engine.ask_safe(pos, "P")
                is_wumpus, _ = self.engine.ask_safe(pos, "W")
                if is_pit or is_wumpus:
                    btn.config(text="⚠️", bg="#FFCCCB") # Light Red
                else:
                    btn.config(text="?", bg="#D3D3D3") # Gray

if __name__ == "__main__":
    root = tk.Tk()
    app = WumpusApp(root)
    root.mainloop()