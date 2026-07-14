function Header() {
    return (
        <div className="bg-gray-50 py-2 sm:py-4 border-b border-gray-200">
            <div className="container mx-auto px-4 text-center">
                <div className="flex justify-center mb-1 sm:mb-2">
                    <img
                        src="/foody_bubble_logo.png"
                        alt="Foody Bubble Logo"
                        className="w-28 sm:w-40 md:w-56 h-auto object-contain"
                    />
                </div>
                <p className="text-gray-600 text-sm sm:text-lg italic">
                    &ldquo;Good food, good mood&rdquo;
                </p>
            </div>
        </div>
    )
}

export default Header

