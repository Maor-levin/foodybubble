import { Link, useNavigate } from 'react-router-dom'
import { useState, useEffect } from 'react'
import { useAuth } from '../../contexts/AuthContext'
import AuthModal from '../modals/AuthModal'

function Navbar() {
    const { user, logout } = useAuth()
    const [showAuthModal, setShowAuthModal] = useState(false)
    const [showUserMenu, setShowUserMenu] = useState(false)
    const [mobileOpen, setMobileOpen] = useState(false)
    const navigate = useNavigate()

    useEffect(() => {
        const handleClickOutside = (e) => {
            if (showUserMenu && !e.target.closest('.user-menu-container')) {
                setShowUserMenu(false)
            }
        }
        document.addEventListener('click', handleClickOutside)
        return () => document.removeEventListener('click', handleClickOutside)
    }, [showUserMenu])

    useEffect(() => {
        if (mobileOpen) {
            document.body.style.overflow = 'hidden'
        } else {
            document.body.style.overflow = ''
        }
        return () => {
            document.body.style.overflow = ''
        }
    }, [mobileOpen])

    const handleLogout = () => {
        logout()
        setShowUserMenu(false)
        setMobileOpen(false)
    }

    const handleCreateRecipeClick = (e) => {
        e.preventDefault()
        setMobileOpen(false)
        if (!user) {
            setShowAuthModal(true)
        } else {
            navigate('/create')
        }
    }

    const navLinkClass = 'text-gray-600 hover:text-orange-500 transition block py-2 md:py-0'

    return (
        <>
            <nav className="bg-gray-50 border-b border-gray-200 sticky top-0 z-50">
                <div className="container mx-auto px-4">
                    <div className="flex justify-between items-center h-16">
                        <Link to="/" className="flex items-center space-x-2 min-w-0" onClick={() => setMobileOpen(false)}>
                            <img
                                src="/foody_bubble_logo.png"
                                alt="Foody Bubble Logo"
                                className="h-10 sm:h-12 w-auto object-contain shrink-0"
                            />
                            <span className="text-lg sm:text-xl font-bold text-gray-800 truncate">Foody Bubble</span>
                        </Link>

                        {/* Desktop nav */}
                        <div className="hidden md:flex items-center space-x-6">
                            <Link to="/" className={navLinkClass}>Home</Link>
                            <a href="/create" onClick={handleCreateRecipeClick} className={`${navLinkClass} cursor-pointer`}>
                                Create Recipe
                            </a>
                            {user && (
                                <Link to="/favorites" className={`${navLinkClass} flex items-center space-x-1`}>
                                    <span>★</span>
                                    <span>Favorites</span>
                                </Link>
                            )}
                            <Link to="/contact" className={navLinkClass}>Contact</Link>

                            {user ? (
                                <div className="relative user-menu-container">
                                    <button
                                        onClick={() => setShowUserMenu(!showUserMenu)}
                                        className="bg-orange-500 text-white px-4 py-2 rounded-lg hover:bg-orange-600 transition flex items-center space-x-2 max-w-[10rem]"
                                    >
                                        <span className="truncate">{user.username}</span>
                                        <svg
                                            className={`w-4 h-4 shrink-0 transition-transform ${showUserMenu ? 'rotate-180' : ''}`}
                                            fill="none"
                                            stroke="currentColor"
                                            viewBox="0 0 24 24"
                                        >
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                                        </svg>
                                    </button>

                                    {showUserMenu && (
                                        <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg py-2 z-50 border border-gray-200">
                                            <button
                                                onClick={() => {
                                                    setShowUserMenu(false)
                                                    navigate('/favorites')
                                                }}
                                                className="w-full text-left px-4 py-2 text-gray-700 hover:bg-gray-100 transition flex items-center space-x-2"
                                            >
                                                <span>★</span>
                                                <span>My Favorites</span>
                                            </button>
                                            <button
                                                onClick={() => {
                                                    setShowUserMenu(false)
                                                    navigate('/profile')
                                                }}
                                                className="w-full text-left px-4 py-2 text-gray-700 hover:bg-gray-100 transition"
                                            >
                                                My Profile
                                            </button>
                                            <button
                                                onClick={handleLogout}
                                                className="w-full text-left px-4 py-2 text-gray-700 hover:bg-gray-100 transition"
                                            >
                                                Logout
                                            </button>
                                        </div>
                                    )}
                                </div>
                            ) : (
                                <button
                                    onClick={() => setShowAuthModal(true)}
                                    className="bg-orange-500 text-white px-4 py-2 rounded-lg hover:bg-orange-600 transition"
                                >
                                    Login
                                </button>
                            )}
                        </div>

                        {/* Mobile hamburger */}
                        <button
                            type="button"
                            className="md:hidden p-2 rounded-lg text-gray-700 hover:bg-gray-200"
                            onClick={() => setMobileOpen(!mobileOpen)}
                            aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
                            aria-expanded={mobileOpen}
                        >
                            {mobileOpen ? (
                                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                                </svg>
                            ) : (
                                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                                </svg>
                            )}
                        </button>
                    </div>
                </div>

                {mobileOpen && (
                    <div className="md:hidden border-t border-gray-200 bg-white px-4 py-3 space-y-1 shadow-lg">
                        <Link to="/" className={navLinkClass} onClick={() => setMobileOpen(false)}>Home</Link>
                        <a href="/create" onClick={handleCreateRecipeClick} className={`${navLinkClass} cursor-pointer`}>
                            Create Recipe
                        </a>
                        {user && (
                            <Link to="/favorites" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                                ★ Favorites
                            </Link>
                        )}
                        <Link to="/contact" className={navLinkClass} onClick={() => setMobileOpen(false)}>Contact</Link>
                        {user ? (
                            <>
                                <Link to="/profile" className={navLinkClass} onClick={() => setMobileOpen(false)}>
                                    My Profile
                                </Link>
                                <button
                                    type="button"
                                    onClick={handleLogout}
                                    className="w-full text-left text-gray-600 hover:text-orange-500 py-2"
                                >
                                    Logout ({user.username})
                                </button>
                            </>
                        ) : (
                            <button
                                type="button"
                                onClick={() => {
                                    setMobileOpen(false)
                                    setShowAuthModal(true)
                                }}
                                className="w-full mt-2 bg-orange-500 text-white px-4 py-2 rounded-lg hover:bg-orange-600 transition"
                            >
                                Login
                            </button>
                        )}
                    </div>
                )}
            </nav>

            <AuthModal isOpen={showAuthModal} onClose={() => setShowAuthModal(false)} />
        </>
    )
}

export default Navbar
