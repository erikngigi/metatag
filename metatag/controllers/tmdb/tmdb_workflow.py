"""Aggregator TMDB metadata selector controller."""

from typing import TYPE_CHECKING, Any

# Imported local pipeline controllers directly into the sub-module context
from metatag.colors import color, colors, cprint
from metatag.models.schemas.tmdb import TMDBMovieSchema

if TYPE_CHECKING:
    from metatag.models.schemas.tmdb import TMDBSearchResultSchema
    from metatag.models.tmdb_model import TMDBModel
    from metatag.views.base_menu import BaseMenuView
    from metatag.views.tv_menu import TVMenuView


class TMDBSelectorController:
    """Manages the interactive selection loop specifically for movies and series using the aggregator TMBD API."""

    def __init__(self, base_menu: BaseMenuView, tmdb: TMDBModel, tvmenu: TVMenuView) -> None:
        self.base_menu = base_menu
        self.tmdb = tmdb
        self.tvmenu = tvmenu

    def execute(self, cli_args: Any) -> None:
        """Execute the search, select and inspect loop until the user stops."""
        while True:
            # Step 1: Choose what to search for, then get the query
            media_type = self.tvmenu.prompt_media_type()
            query = self.tvmenu.prompt_search_query()

            # Step 2: Fuzzy search using TMDB model multi search endpoint
            search_results = self.tmdb.fuzzy_search(query, media_type=media_type)

            if not search_results:
                cprint(colors.YELLOW, f"No movies found matching the pattern '{query}'.")
                continue

            # Step 3: Format and prompt for movie selection
            result_choices = []
            for result in search_results:
                label = f"{result.title} ({result.year}) [{result.media_type}]"
                result_choices.append({"name": label, "value": result})

            selected: TMDBMovieSchema = self.tvmenu.prompt_movie_selection(result_choices)

            # Step 4: Print what was selected so the search output can be verified
            cprint(colors.CYAN, f"Selected: {selected.title}")
            cprint(colors.CYAN, f"  source_id : {selected.source_id}")
            cprint(colors.CYAN, f"  media_type: {selected.media_type}")
            cprint(colors.CYAN, f"  year      : {selected.year if selected.year is not None else 'TBA'}")
            cprint(colors.CYAN, f"  poster    : {selected.poster_url or 'None'}")

            # Step 5: Loop control
            search_again = self.base_menu.prompt_confirmation(
                message="Search again?",
                default=True,
            )

            if not search_again:
                return

            self.base_menu.clear_screen()
