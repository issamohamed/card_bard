import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk, ImageSequence
import requests
from io import BytesIO
import threading
from datetime import datetime
import scraper
import os


class CardTrackerApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Card Bard")
        self.root.configure(bg='black')

        # Window setup - full screen for GIFs
        window_width = 900
        window_height = 700
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        self.root.geometry(f'{window_width}x{window_height}+{x}+{y}')

        # Fonts - WHITE and BOLD, no background
        self.title_font = tkfont.Font(family='Monaco', size=28, weight='bold')
        self.subtitle_font = tkfont.Font(family='Monaco', size=16, weight='bold')
        self.option_font = tkfont.Font(family='Monaco', size=18, weight='bold')
        self.terminal_font = tkfont.Font(family='Monaco', size=14, weight='bold')
        self.card_font = tkfont.Font(family='Monaco', size=12, weight='bold')
        self.small_font = tkfont.Font(family='Monaco', size=10, weight='bold')

        # Load GIFs
        self.background_gif_frames = self.load_gif('card_bard_background.gif', window_width, window_height)
        self.loading_gif_frames = self.load_gif('card_bard_loading_wave.gif', window_width, window_height)
        self.current_gif_frame = 0
        self.gif_animation_id = None

        # State
        self.selected_game = None
        self.selected_index = 0
        self.games = [
            ("Magic: The Gathering", "magic"),
            ("Yu-Gi-Oh!", "yugioh"),
            ("Pokémon", "pokemon")
        ]

        # Show home screen
        self.show_home_screen()

    def load_gif(self, filename, width, height):
        """Load GIF frames and stretch to full screen"""
        try:
            # Try multiple locations
            paths_to_try = [
                filename,  # Current directory
                os.path.join(os.path.dirname(__file__), filename),  # Script directory
                os.path.join(os.getcwd(), filename)  # Working directory
            ]

            gif = None
            for path in paths_to_try:
                if os.path.exists(path):
                    print(f"[GIF] Loading from: {path}")
                    gif = Image.open(path)
                    break

            if gif is None:
                print(f"[GIF] ✗ File not found: {filename}")
                print(f"[GIF] Searched in: {paths_to_try}")
                return None

            frames = []
            try:
                while True:
                    # Stretch frame to full window size
                    frame = gif.copy().resize((width, height), Image.Resampling.LANCZOS)
                    frames.append(ImageTk.PhotoImage(frame))
                    gif.seek(len(frames))
            except EOFError:
                pass

            print(f"[GIF] ✓ Loaded {len(frames)} frames from {filename}")
            return frames if frames else None
        except Exception as e:
            print(f"[GIF] ✗ Error loading {filename}: {e}")
            return None

    def animate_gif(self, label, frames):
        """Animate GIF background"""
        if frames and len(frames) > 0:
            try:
                self.current_gif_frame = (self.current_gif_frame + 1) % len(frames)
                label.configure(image=frames[self.current_gif_frame])
                self.gif_animation_id = self.root.after(50, self.animate_gif, label, frames)
            except tk.TclError:
                # Widget was destroyed, stop animation
                self.gif_animation_id = None

    def stop_gif_animation(self):
        """Stop GIF animation"""
        if self.gif_animation_id:
            self.root.after_cancel(self.gif_animation_id)
            self.gif_animation_id = None

    def show_home_screen(self):
        # Clear window
        for widget in self.root.winfo_children():
            widget.destroy()

        self.stop_gif_animation()
        self.selected_index = 0

        # Main container
        main_container = tk.Frame(self.root, bg='black')
        main_container.pack(fill=tk.BOTH, expand=True)

        # GIF Background - FULL SCREEN
        if self.background_gif_frames:
            gif_label = tk.Label(main_container, bg='black')
            gif_label.place(x=0, y=0, width=900, height=700)
            self.current_gif_frame = 0
            self.animate_gif(gif_label, self.background_gif_frames)

        # Game options - placed directly on main_container (no frame)
        self.option_labels = []

        # Calculate positions for right side (75% from left, centered vertically)
        start_y = 250  # Starting Y position
        spacing = 100  # Space between buttons

        for i, (game_name, game_id) in enumerate(self.games):
            # Label placed directly on main container - no frame wrapper
            label = tk.Label(main_container, text=game_name, fg='white', bg='#000080',
                             font=self.option_font, padx=30, pady=15,
                             highlightthickness=0, highlightbackground='black')
            # Place at right side
            y_pos = start_y + (i * spacing)
            label.place(x=675, y=y_pos, anchor='center')

            self.option_labels.append(label)

        # Highlight first option
        self.update_selection()

        # Bind keyboard - Arrow keys AND WASD
        self.root.bind('<Up>', self.move_up)
        self.root.bind('<Down>', self.move_down)
        self.root.bind('<w>', self.move_up)
        self.root.bind('<W>', self.move_up)
        self.root.bind('<s>', self.move_down)
        self.root.bind('<S>', self.move_down)
        self.root.bind('<Return>', self.select_game)
        self.root.bind('<space>', self.select_game)

    def move_up(self, event):
        self.selected_index = (self.selected_index - 1) % len(self.games)
        self.update_selection()

    def move_down(self, event):
        self.selected_index = (self.selected_index + 1) % len(self.games)
        self.update_selection()

    def update_selection(self):
        for i, label in enumerate(self.option_labels):
            if i == self.selected_index:
                # Red border around selected option
                label.configure(highlightthickness=3, highlightbackground='red')
            else:
                # No border for unselected
                label.configure(highlightthickness=0)

    def select_game(self, event=None):
        self.selected_game = self.games[self.selected_index][1]
        self.show_search_screen()

    def show_search_screen(self):
        # Clear window
        for widget in self.root.winfo_children():
            widget.destroy()

        # Unbind old keys
        for key in ['<Up>', '<Down>', '<w>', '<W>', '<s>', '<S>', '<Return>', '<space>']:
            self.root.unbind(key)

        # Main container
        main_container = tk.Frame(self.root, bg='black')
        main_container.pack(fill=tk.BOTH, expand=True)

        # GIF Background - FULL SCREEN
        if self.background_gif_frames:
            gif_label = tk.Label(main_container, bg='black')
            gif_label.place(x=0, y=0, width=900, height=700)
            self.current_gif_frame = 0
            self.animate_gif(gif_label, self.background_gif_frames)

        # Prompt - placed directly on main_container
        prompt = tk.Label(main_container, text="insert card name",
                          fg='white', bg='black', font=self.subtitle_font)
        prompt.place(relx=0.5, y=250, anchor='center')

        # Input box - placed directly on main_container
        self.search_entry = tk.Entry(main_container, bg='#1a1a1a', fg='white',
                                     font=self.terminal_font,
                                     insertbackground='white',
                                     relief=tk.FLAT, bd=0,
                                     highlightthickness=2,
                                     highlightbackground='white',
                                     highlightcolor='white',
                                     width=35, justify='center')
        self.search_entry.place(relx=0.5, y=310, anchor='center')
        self.search_entry.focus()
        self.search_entry.bind('<Return>', lambda e: self.search_card())

        # Status label - placed directly on main_container
        self.status_label = tk.Label(main_container, text="",
                                     fg='red', bg='black',
                                     font=self.card_font)
        self.status_label.place(relx=0.5, y=370, anchor='center')

        # Back button hint - placed directly on main_container
        back_hint = tk.Label(main_container, text="Press ESC to go back",
                             fg='#666666', bg='black', font=self.small_font)
        back_hint.place(relx=0.5, y=450, anchor='center')

        self.root.bind('<Escape>', lambda e: self.show_home_screen())

    def show_loading_screen(self):
        # DON'T clear window - keep search input visible
        # Just change the GIF background and add loading text

        self.stop_gif_animation()

        # Find and update the main container
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Frame):
                # This is the main_container
                # Clear the old GIF label
                for child in widget.winfo_children():
                    if isinstance(child, tk.Label) and not hasattr(child, 'cget'):
                        continue
                    try:
                        if child.cget('image'):
                            child.destroy()
                    except:
                        pass

                # Add loading GIF background
                if self.loading_gif_frames:
                    gif_label = tk.Label(widget, bg='black')
                    gif_label.place(x=0, y=0, width=900, height=700)
                    gif_label.lower()  # Send to back
                    self.current_gif_frame = 0
                    self.animate_gif(gif_label, self.loading_gif_frames)
                break

        # Disable the search entry
        self.search_entry.config(state='disabled')

        # Update status label to show "searching codex"
        self.status_label.config(text="searching codex", fg='white', font=self.subtitle_font)

    def search_card(self):
        card_name = self.search_entry.get().strip()
        if not card_name:
            return

        # Show loading screen
        self.show_loading_screen()

        # Search in thread
        thread = threading.Thread(target=self.search_card_thread, args=(card_name,))
        thread.daemon = True
        thread.start()

    def search_card_thread(self, card_name):
        try:
            card_data = scraper.search_card(card_name, self.selected_game)

            if card_data is None:
                self.root.after(0, lambda: self.handle_card_not_found())
            else:
                self.root.after(0, lambda: self.display_card(card_data))

        except Exception as e:
            self.root.after(0, lambda: self.handle_search_error(str(e)))

    def handle_card_not_found(self):
        self.show_search_screen()
        self.status_label.config(text="Card doesn't exist. Try again.", fg='red')
        self.search_entry.delete(0, tk.END)
        self.search_entry.focus()

    def handle_search_error(self, error):
        self.show_search_screen()
        self.status_label.config(text=f"Error: {error}", fg='red')
        self.search_entry.delete(0, tk.END)
        self.search_entry.focus()

    def display_card(self, card_data):
        # Clear window
        for widget in self.root.winfo_children():
            widget.destroy()

        self.stop_gif_animation()

        # Black background
        self.root.configure(bg='black')

        # ESC button - black background, white text, no border
        esc_button = tk.Button(self.root, text="ESC",
                               command=self.show_home_screen,
                               bg='black', fg='white',
                               font=self.small_font,
                               relief=tk.FLAT,
                               activebackground='black',
                               activeforeground='white',
                               padx=15, pady=8,
                               cursor='hand2',
                               bd=0,
                               highlightthickness=0,
                               borderwidth=0)
        esc_button.place(x=10, y=10)

        # Hover effect for ESC button - only add white border on hover
        def on_enter(e):
            esc_button.config(bg='black', highlightthickness=2, highlightbackground='white')

        def on_leave(e):
            esc_button.config(bg='black', highlightthickness=0)

        esc_button.bind('<Enter>', on_enter)
        esc_button.bind('<Leave>', on_leave)

        # Main container - NO SCROLLING
        main_frame = tk.Frame(self.root, bg='black')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=40, pady=60)

        # LEFT SIDE: Card Image (top-left)
        left_frame = tk.Frame(main_frame, bg='black')
        left_frame.pack(side=tk.LEFT, anchor='n', padx=(0, 30))

        # Card image
        try:
            if card_data['image_url']:
                response = requests.get(card_data['image_url'], timeout=10)
                img_data = Image.open(BytesIO(response.content))

                # Card image size
                img_data.thumbnail((280, 392), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img_data)

                img_label = tk.Label(left_frame, image=photo, bg='black', bd=0)
                img_label.image = photo
                img_label.pack()
        except:
            placeholder = tk.Label(left_frame, text="[Card Image]",
                                   fg='#666666', bg='black', font=self.subtitle_font,
                                   width=18, height=12)
            placeholder.pack()

        # RIGHT SIDE: Info + Graph
        right_frame = tk.Frame(main_frame, bg='black')
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, anchor='n')

        # Info section (top-right)
        info_frame = tk.Frame(right_frame, bg='black')
        info_frame.pack(anchor='w', pady=(0, 20))

        # Card name - GREEN and capitalize "Name"
        name_label = tk.Label(info_frame, text=f"Name: {card_data['name']}",
                              fg='#00ff00', bg='black', font=self.card_font,
                              anchor='w', justify='left')
        name_label.pack(anchor='w', pady=3)

        # Current price - GREEN and BOLD
        price_label = tk.Label(info_frame,
                               text=f"current price: ${card_data['price']:.2f}",
                               fg='#00ff00', bg='black', font=self.card_font,
                               anchor='w', justify='left')
        price_label.pack(anchor='w', pady=3)

        # Graph section (below info, top-right area)
        graph_frame = tk.Frame(right_frame, bg='black')
        graph_frame.pack(fill=tk.BOTH, expand=True)

        # Bar graph
        self.create_chartjs_bar_graph(graph_frame, card_data)

        # Line chart for graded prices (below bar graph, small)
        self.create_graded_line_chart(graph_frame, card_data)

    def create_chartjs_bar_graph(self, parent, card_data):
        """Create Chart.js style BAR graph with black background - SMALLER SIZE"""
        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

            # Create figure with BLACK background - SMALLER
            fig = Figure(figsize=(6, 3.5), facecolor='black')
            ax = fig.add_subplot(111)
            ax.set_facecolor('black')

            # Extract all 3 prices
            current_price = card_data.get('price', 0)
            market_price = card_data.get('market_price', 0)
            last_sold = card_data.get('last_sold', 0)

            # Bar data - ALL 3 PRICES
            categories = ['Current Price', 'Market Price', 'Last Sold']
            prices = [current_price, market_price, last_sold]
            colors = ['#36A2EB', '#FF6384', '#FFCE56']  # Blue, Pink, Yellow

            # Create bar chart
            bars = ax.bar(categories, prices, color=colors, width=0.6, edgecolor='white', linewidth=1.5)

            # Y-axis: $0 to $1500, $50 increments
            ax.set_ylim(0, 1500)
            y_ticks = list(range(0, 1501, 150))  # Fewer ticks for smaller graph
            ax.set_yticks(y_ticks)
            ax.set_yticklabels([f'${y}' for y in y_ticks], color='white', fontsize=7)

            # X-axis labels - smaller font
            ax.set_xticks(range(len(categories)))
            ax.set_xticklabels(categories, color='white', fontsize=8, rotation=0)

            # Grid (white on black)
            ax.grid(True, axis='y', color='#333333', linestyle='-', linewidth=0.8, alpha=0.5)
            ax.set_axisbelow(True)

            # Labels (white text) - smaller
            ax.set_ylabel('Price (USD)', fontsize=9, color='white')
            ax.set_title(f'Price Comparison', fontsize=11, color='white', pad=10)

            # Add value labels on top of bars - smaller
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2., height,
                        f'${height:.2f}',
                        ha='center', va='bottom', color='white', fontsize=8, weight='bold')

            # Spines (white)
            for spine in ax.spines.values():
                spine.set_edgecolor('white')
                spine.set_linewidth(1)

            # Ticks (white)
            ax.tick_params(colors='white', labelsize=7)

            fig.tight_layout()

            # Embed
            canvas_widget = FigureCanvasTkAgg(fig, parent)
            canvas_widget.draw()
            canvas_widget.get_tk_widget().pack()

        except Exception as e:
            print(f"[GRAPH] Error: {e}")
            import traceback
            traceback.print_exc()

    def create_graded_line_chart(self, parent, card_data):
        """Create Chart.js style LINE chart for graded card prices - SMALL"""
        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

            # Get graded prices
            graded = card_data.get('graded_prices', {})

            # Only show if at least ONE value is non-zero
            if not graded or all(v == 0 for v in graded.values()):
                print("[LINE CHART] Skipping - all graded prices are zero")
                return

            print(f"[LINE CHART] Rendering with data: {graded}")

            # Create figure with BLACK background - VERY SMALL
            fig = Figure(figsize=(6, 2.5), facecolor='black')
            ax = fig.add_subplot(111)
            ax.set_facecolor('black')

            # Data
            grades = ['Ungraded', 'Grade 7', 'Grade 8', 'Grade 9', 'PSA 10']
            prices = [
                graded.get('ungraded', 0),
                graded.get('grade_7', 0),
                graded.get('grade_8', 0),
                graded.get('grade_9', 0),
                graded.get('psa_10', 0)
            ]

            # Colors for each grade
            colors = ['#36A2EB', '#4BC0C0', '#FF9F40', '#FF6384', '#9966FF']

            # Plot line with colored markers
            for i, (grade, price, color) in enumerate(zip(grades, prices, colors)):
                if price > 0:
                    ax.plot(i, price, 'o', color=color, markersize=8,
                            markeredgecolor='white', markeredgewidth=1.5)

            # Connect points with white line
            valid_indices = [i for i, p in enumerate(prices) if p > 0]
            valid_prices = [p for p in prices if p > 0]
            if len(valid_indices) > 1:
                ax.plot(valid_indices, valid_prices, '-', color='white', linewidth=1.5, alpha=0.5)

            # Y-axis: $0 to $1500, same as bar chart
            ax.set_ylim(0, 1500)
            y_ticks = list(range(0, 1501, 300))  # Fewer ticks
            ax.set_yticks(y_ticks)
            ax.set_yticklabels([f'${y}' for y in y_ticks], color='white', fontsize=7)

            # X-axis
            ax.set_xlim(-0.5, len(grades) - 0.5)
            ax.set_xticks(range(len(grades)))
            ax.set_xticklabels(grades, color='white', fontsize=7, rotation=15, ha='right')

            # Grid (white on black)
            ax.grid(True, axis='y', color='#333333', linestyle='-', linewidth=0.8, alpha=0.5)
            ax.set_axisbelow(True)

            # Labels (white text) - smaller
            ax.set_ylabel('Price (USD)', fontsize=8, color='white')
            ax.set_title('Graded Card Prices', fontsize=9, color='white', pad=8)

            # Spines (white)
            for spine in ax.spines.values():
                spine.set_edgecolor('white')
                spine.set_linewidth(1)

            # Ticks (white)
            ax.tick_params(colors='white', labelsize=6)

            fig.tight_layout()

            # Embed
            canvas_widget = FigureCanvasTkAgg(fig, parent)
            canvas_widget.draw()
            canvas_widget.get_tk_widget().pack(pady=(5, 0))

        except Exception as e:
            print(f"[LINE CHART] Error: {e}")
            import traceback
            traceback.print_exc()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    try:
        app = CardTrackerApp()
        app.run()
    except Exception as e:
        print(f"[ERROR] Failed to start app: {e}")
        import traceback

        traceback.print_exc()