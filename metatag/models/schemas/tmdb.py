"""TMDB Aggregator API Data Validation and Serialization Schemas.

Provides Pydantic schemas to validate and sanitize incoming JSON payloads
from the aggregator's TMDB-backed endpoints, preventing structural key errors
and enforcing strict type safety before data flows down to application controllers.

Exported Schemas:
    TMDBSearchResultSchema: Validates a single entry from the search endpoint.
    TMDBMovieSchema: Validates movie detail metadata and builds display labels.
    TMDBSeasonSummarySchema: Validates the season stubs embedded in a show payload.
    TMDBShowSchema: Validates TV show metadata and calculates broadcast year ranges.
    TMDBSeasonSchema: Validates season metrics and builds summary labels.
    TMDBEpisodeSchema: Validates individual episode data and generates naming tokens.
    TMDBSeasonDetailsSchema: Validates the season-details envelope (season + episodes).
"""

from typing import List, Optional

from pydantic import BaseModel, Field

# Statuses that indicate a series is still in production / airing.
_ACTIVE_STATUSES = {"running", "returning series", "in production"}


class TMDBSearchResultSchema(BaseModel):
    """Pydantic schema representing one item returned by the search endpoint.

    The search endpoint returns a JSON array of these lightweight entries. They carry
    just enough information to render a selection menu before a details call is made.

    Attributes:
        source (str): Upstream provider name (e.g., "tmdb").
        source_id (int): Unique identifier assigned by the upstream provider.
        media_type (str): Kind of entry, e.g. "series" or "movie".
        title (str): Localised display title.
        original_title (Optional[str]): Title in the original language, if provided.
        poster_url (Optional[str]): Absolute poster image URL or None when unavailable.
        year (Optional[int]): Release / first-air year or None when unknown.

    Properties:
        display_label (str): Generates a formatted descriptive string for terminal menus.

    Raises:
        pydantic.ValidationError: If the payload contains invalid data types or lacks mandatory fields.
    """

    source: str = "tmdb"
    source_id: int
    media_type: str
    title: str
    original_title: Optional[str] = None
    poster_url: Optional[str] = None
    year: Optional[int] = None

    @property
    def display_label(self) -> str:
        """Generates the clean UI text string out of validated properties."""
        year_str = str(self.year) if self.year is not None else "TBA"
        return f"{self.title} ({year_str}) [{self.media_type}]"


class TMDBMovieSchema(BaseModel):
    """Pydantic schema representing a validated movie entity from the aggregator API.

    This schema enforces structural integrity for the movie details endpoint,
    shielding controllers from raw dictionary lookups.

    Attributes:
        source (str): Upstream provider name (e.g., "tmdb").
        source_id (int): Unique identifier assigned by the upstream provider.
        title (str): Localised display title of the movie.
        original_title (Optional[str]): Title in the original language.
        year (Optional[int]): Release year or None when unknown.
        plot (Optional[str]): Synopsis text.
        genres (List[str]): Genre names (defaults to an empty list).
        rating (Optional[float]): Average audience rating on a 0-10 scale.
        poster_url (Optional[str]): Absolute poster image URL or None.
        is_anime (Optional[bool]): Anime classification flag; None when undetermined.
        media_type (str): Entry kind (defaults to "movie").
        runtime_minutes (Optional[int]): Running time in minutes.

    Properties:
        runtime_label (str): Human-readable runtime such as "1h 52m".
        file_name (str): Safe-to-use "Title (Year)" token for automatic file renaming.

    Raises:
        pydantic.ValidationError: If the payload contains invalid data types or lacks mandatory fields.
    """

    source: str = "tmdb"
    source_id: int
    title: str
    original_title: Optional[str] = None
    year: Optional[int] = None
    plot: Optional[str] = None
    genres: List[str] = Field(default_factory=list)
    rating: Optional[float] = None
    poster_url: Optional[str] = None
    is_anime: Optional[bool] = None
    media_type: str = "movie"
    runtime_minutes: Optional[int] = None

    @property
    def runtime_label(self) -> str:
        """Formats the runtime as hours and minutes, or 'Unknown' when missing."""
        if not self.runtime_minutes:
            return "Unknown"
        hours, minutes = divmod(self.runtime_minutes, 60)
        if hours:
            return f"{hours}h {minutes:02d}m"
        return f"{minutes}m"

    @property
    def file_name(self) -> str:
        """Derives the 'Title (Year)' token used for naming movie files."""
        return f"{self.title} ({self.year})" if self.year is not None else self.title


class TMDBSeasonSummarySchema(BaseModel):
    """Pydantic schema representing a season stub embedded in a TV show payload.

    The show details endpoint lists every season in lightweight form. Use
    ``TMDBSeasonSchema`` for the richer season-details endpoint.

    Attributes:
        season_number (int): Numerical sequence order of the season (0 is typically specials).
        name (str): Display name of the season (defaults to "Unnamed Season").
        episode_count (Optional[int]): Number of episodes in the season.
        premiere_date (Optional[str]): ISO 8601 date (YYYY-MM-DD) of the first episode.
        plot (Optional[str]): Season synopsis text.
        poster_url (Optional[str]): Absolute poster image URL or None.
        rating (Optional[float]): Season rating on a 0-10 scale, often null.

    Properties:
        summary_label (str): Generates a formatted descriptive string for terminal menus.

    Raises:
        pydantic.ValidationError: If payload types break parsing rules or lack the season number.
    """

    season_number: int
    name: str = "Unnamed Season"
    episode_count: Optional[int] = None
    premiere_date: Optional[str] = None
    plot: Optional[str] = None
    poster_url: Optional[str] = None
    rating: Optional[float] = None

    @property
    def summary_label(self) -> str:
        """Generates the clean UI text string out of validated properties."""
        ep_count_str = f"{self.episode_count} episodes" if self.episode_count is not None else "TBA"
        return f"Season {self.season_number} ({ep_count_str})"


class TMDBShowSchema(BaseModel):
    """Pydantic schema representing a validated TV show entity from the aggregator API.

    This schema enforces structural integrity and handles data validation for top-level
    series properties returned from the show details endpoint, including the embedded
    season stubs.

    Attributes:
        source (str): Upstream provider name (e.g., "tmdb").
        source_id (int): Unique identifier assigned by the upstream provider.
        title (str): Localised display title of the series.
        original_title (Optional[str]): Title in the original language.
        year (Optional[int]): First-air year or None when unknown.
        plot (Optional[str]): Synopsis text.
        genres (List[str]): Genre names (defaults to an empty list).
        rating (Optional[float]): Average audience rating on a 0-10 scale.
        poster_url (Optional[str]): Absolute poster image URL or None.
        is_anime (Optional[bool]): Anime classification flag; None when undetermined.
        media_type (str): Entry kind (defaults to "series").
        end_year (Optional[int]): Year of the series finale or None while still airing.
        total_seasons (Optional[int]): Total number of seasons.
        total_episodes (Optional[int]): Total number of episodes across all seasons.
        original_language (Optional[str]): ISO 639-1 code of the original language.
        status (str): Production status (e.g., "ended", "running").
        seasons (List[TMDBSeasonSummarySchema]): Season stubs (defaults to an empty list).

    Properties:
        year_range (str): Computes a human-readable representation of the show's broadcast span.

    Raises:
        pydantic.ValidationError: If the payload contains invalid data types or lacks mandatory fields.
    """

    source: str = "tmdb"
    source_id: int
    title: str
    original_title: Optional[str] = None
    year: Optional[int] = None
    plot: Optional[str] = None
    genres: List[str] = Field(default_factory=list)
    rating: Optional[float] = None
    poster_url: Optional[str] = None
    is_anime: Optional[bool] = None
    media_type: str = "series"
    end_year: Optional[int] = None
    total_seasons: Optional[int] = None
    total_episodes: Optional[int] = None
    original_language: Optional[str] = "Unknown"
    status: str = "unknown"
    seasons: List[TMDBSeasonSummarySchema] = Field(default_factory=list)

    @property
    def year_range(self) -> str:
        """Derived property logic wrapped safely within the schema data boundary."""
        start_year = str(self.year) if self.year is not None else "TBA"
        if self.status.lower() in _ACTIVE_STATUSES:
            return f"{start_year} - Present"
        end_year = str(self.end_year) if self.end_year is not None else "TBA"
        return f"{start_year} - {end_year}"


class TMDBSeasonSchema(BaseModel):
    """Pydantic schema representing the season block from the season details endpoint.

    This schema validates structural metrics for a specific season, providing
    clean formatting methods to standardise data for interactive terminal selection menus.

    Attributes:
        source (str): Upstream provider name (e.g., "tmdb").
        source_id (str): Composite identifier such as "tv:1414:3" (show id and season number).
        season_number (int): Numerical sequence order of the season within the series run.
        name (str): Display name of the season (defaults to "Unnamed Season").
        episode_count (Optional[int]): Total number of episodes in this season.
        premiere_date (Optional[str]): ISO 8601 date of the season's first episode.
        end_date (Optional[str]): ISO 8601 date of the season's final episode.
        plot (Optional[str]): Season synopsis text.
        poster_url (Optional[str]): Absolute poster image URL or None.

    Properties:
        summary_label (str): Generates a formatted descriptive string for terminal user interfaces.

    Raises:
        pydantic.ValidationError: If payload types break parsing rules or lack identifier keys.
    """

    source: str = "tmdb"
    source_id: str
    season_number: int
    name: str = "Unnamed Season"
    episode_count: Optional[int] = None
    premiere_date: Optional[str] = None
    end_date: Optional[str] = None
    plot: Optional[str] = None
    poster_url: Optional[str] = None

    @property
    def summary_label(self) -> str:
        """Generates the clean UI text string out of validated properties."""
        ep_count_str = f"{self.episode_count} episodes" if self.episode_count is not None else "TBA"
        return f"Season {self.season_number} ({ep_count_str})"


class TMDBEpisodeSchema(BaseModel):
    """Pydantic schema representing an individual episode entry.

    This schema isolates structural data for individual episodes, protecting file
    handling pipelines from missing naming attributes and facilitating safe token generation.

    Attributes:
        source (str): Upstream provider name (e.g., "tmdb").
        episode_id (str): Unique episode identifier assigned by the upstream provider.
        season (int): Numerical sequence order of the parent season.
        number (Optional[int]): Numerical sequence order of the episode within its season.
        type (str): Categorization flag (e.g., "standard", "finale", "mid_season").
        name (str): Title label of the episode (defaults to "Untitled Episode").
        air_date (Optional[str]): ISO 8601 air date (YYYY-MM-DD) or None.
        runtime_minutes (Optional[int]): Episode running time in minutes.
        rating (Optional[float]): Episode rating on a 0-10 scale.
        formatted_episode_name (Optional[str]): Pre-built name from the aggregator,
            e.g. "The Shield S03E01 - Playing Tight".

    Properties:
        marker (str): Derives a standard token (e.g., SxxExx or Sxx-SPCL) for automatic file renaming.

    Raises:
        pydantic.ValidationError: If structural tracking bounds or mandatory integer data are invalid.
    """

    source: str = "tmdb"
    episode_id: str
    season: int
    number: Optional[int] = None
    type: str = "standard"
    name: str = Field(default="Untitled Episode")
    air_date: Optional[str] = None
    runtime_minutes: Optional[int] = None
    rating: Optional[float] = None
    formatted_episode_name: Optional[str] = None

    @property
    def marker(self) -> str:
        """Derives the SxxExx tracking token cleanly."""
        if self.number is not None:
            return f"S{self.season:02d}E{self.number:02d}"
        is_special = self.type in {"special", "significant_special"}
        return f"S{self.season:02d}-SPCL" if is_special else f"S{self.season:02d}-SHORT"


class TMDBSeasonDetailsSchema(BaseModel):
    """Pydantic schema representing the full season details response envelope.

    The season details endpoint returns an object holding the season metadata plus
    the list of its episodes. This wrapper validates both in a single pass.

    Attributes:
        season (TMDBSeasonSchema): Validated season metadata block.
        episodes (List[TMDBEpisodeSchema]): Validated episodes (defaults to an empty list).

    Properties:
        episode_markers (List[str]): Ordered list of SxxExx tokens for every episode.

    Raises:
        pydantic.ValidationError: If the season block or any episode entry is invalid.
    """

    season: TMDBSeasonSchema
    episodes: List[TMDBEpisodeSchema] = Field(default_factory=list)

    @property
    def episode_markers(self) -> List[str]:
        """Collects the tracking tokens of every episode in order."""
        return [episode.marker for episode in self.episodes]
