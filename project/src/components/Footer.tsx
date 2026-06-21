import React from 'react';

const Footer: React.FC = () => {
  return (
    <footer className="bg-gray-900 text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          <div>
            <h3 className="text-xl font-bold mb-4">Tourist Chatbot</h3>
            <p className="text-gray-400">
              AI-powered travel assistant designed to make destination discovery easier and more engaging.
            </p>
          </div>

          <div>
            <h4 className="text-lg font-semibold mb-4">Quick Links</h4>
            <ul className="space-y-2">
              <li><a href="#" className="text-gray-400 hover:text-white transition duration-300">Home</a></li>
              <li><a href="#features" className="text-gray-400 hover:text-white transition duration-300">Features</a></li>
              <li><a href="#benefits" className="text-gray-400 hover:text-white transition duration-300">Benefits</a></li>
              <li><a href="#testimonials" className="text-gray-400 hover:text-white transition duration-300">Testimonials</a></li>
              <li><a href="#contact" className="text-gray-400 hover:text-white transition duration-300">Contact</a></li>
            </ul>
          </div>

          <div>
            <h4 className="text-lg font-semibold mb-4">Project</h4>
            <ul className="space-y-2">
              <li><a href="https://github.com" target="_blank" rel="noreferrer" className="text-gray-400 hover:text-white transition duration-300">GitHub</a></li>
              <li><a href="#contact" className="text-gray-400 hover:text-white transition duration-300">Demo</a></li>
              <li><a href="#features" className="text-gray-400 hover:text-white transition duration-300">Architecture</a></li>
            </ul>
          </div>

          <div>
            <h4 className="text-lg font-semibold mb-4">Contact</h4>
            <ul className="space-y-2 text-gray-400">
              <li>Email: yourname@example.com</li>
              <li>Portfolio: your-portfolio.com</li>
              <li>Location: India</li>
            </ul>
          </div>
        </div>

        <div className="border-t border-gray-800 mt-12 pt-8 flex flex-col md:flex-row justify-between items-center">
          <p className="text-gray-400">© 2026 Tourist Chatbot. Built for portfolio showcase.</p>
        </div>
      </div>
    </footer>
  );
};

export default Footer;