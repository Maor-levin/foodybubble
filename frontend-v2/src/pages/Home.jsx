import { useState, useEffect } from 'react'
import RecipeCard from '../components/recipe/RecipeCard'
import SearchBar from '../components/ui/SearchBar'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import ErrorAlert from '../components/ui/ErrorAlert'
import { recipeAPI } from '../utils/api'

const PAGE_SIZE = 24

function Home() {
  const [recipes, setRecipes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)

  const fetchRecipes = async (query = '', nextOffset = 0, append = false) => {
    try {
      setLoading(true)
      const response = await recipeAPI.search(query, { limit: PAGE_SIZE, offset: nextOffset })
      const data = response.data
      const items = Array.isArray(data) ? data : (data.items || [])
      const totalCount = Array.isArray(data) ? data.length : (data.total ?? items.length)

      setRecipes((prev) => (append ? [...prev, ...items] : items))
      setTotal(totalCount)
      setOffset(nextOffset)
      setError(null)
    } catch (err) {
      console.error('Error fetching recipes:', err)

      let errorMsg = 'Failed to load recipes.'
      if (err.response) {
        errorMsg += ` Status: ${err.response.status}. `
        if (err.response.data?.detail) {
          errorMsg += err.response.data.detail
        }
      } else if (err.request) {
        errorMsg += ' Network error - backend may be unreachable.'
      } else {
        errorMsg += ` Error: ${err.message}`
      }
      setError(errorMsg)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchRecipes()
  }, [])

  const handleSearch = () => {
    fetchRecipes(searchQuery, 0, false)
  }

  const hasMore = recipes.length < total

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="text-center mb-12">
        <h1 className="text-2xl sm:text-4xl font-bold text-gray-900 mb-3">
          Welcome to Foody Bubble
        </h1>
        <p className="text-base sm:text-lg text-gray-600">
          Discover and share amazing recipes
        </p>
      </div>

      <div className="max-w-2xl mx-auto mb-8">
        <div className="flex gap-3">
          <div className="flex-1">
            <SearchBar
              value={searchQuery}
              onChange={setSearchQuery}
              placeholder="Search recipes by title, description, or author..."
              resultCount={null}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              onClear={() => {
                setSearchQuery('')
                fetchRecipes('', 0, false)
              }}
            />
          </div>
          <button
            onClick={handleSearch}
            className="px-6 py-2 bg-orange-500 text-white font-semibold rounded-lg hover:bg-orange-600 transition-colors duration-200"
          >
            Search
          </button>
        </div>
        {searchQuery && (
          <div className="mt-2 text-sm text-gray-600 text-center">
            {total} {total === 1 ? 'result' : 'results'}
          </div>
        )}
      </div>

      <div className="mb-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-6">
          {searchQuery ? 'Search Results' : 'All Recipes'}
        </h2>

        {loading && recipes.length === 0 ? (
          <LoadingSpinner message={searchQuery ? 'Searching...' : 'Loading recipes...'} />
        ) : error ? (
          <ErrorAlert message={error} className="text-center py-6" />
        ) : recipes.length === 0 ? (
          <div className="text-center py-12 bg-gray-50 rounded-lg">
            <p className="text-gray-500 text-lg">
              {searchQuery ? `No recipes found matching "${searchQuery}"` : 'No recipes yet. Be the first to create one!'}
            </p>
            {searchQuery && (
              <button
                onClick={() => {
                  setSearchQuery('')
                  fetchRecipes('', 0, false)
                }}
                className="mt-4 text-yellow-700 hover:text-yellow-800 font-medium"
              >
                Clear search
              </button>
            )}
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
              {recipes.map((recipe) => (
                <RecipeCard key={recipe.id} recipe={recipe} />
              ))}
            </div>
            {hasMore && (
              <div className="text-center mt-8">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => fetchRecipes(searchQuery, offset + PAGE_SIZE, true)}
                  className="px-6 py-2 bg-white border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 font-medium disabled:opacity-50"
                >
                  {loading ? 'Loading…' : 'Load more'}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

export default Home
