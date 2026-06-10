import logoImage from "@assets/ChatGPT Image Nov 5, 2025, 09_18_47 PM.png";

interface LogoProps {
  className?: string;
  onClick?: () => void;
}

export function Logo({ className = "w-20 h-20", onClick }: LogoProps) {
  const logoContent = (
    <div className={`${className} relative ${onClick ? 'cursor-pointer hover:scale-105 transition-transform' : ''}`}>
      <img 
        src={logoImage} 
        alt="MindLift AI Logo" 
        className="w-full h-full object-contain"
      />
    </div>
  );

  if (onClick) {
    return (
      <button onClick={onClick} data-testid="button-logo">
        {logoContent}
      </button>
    );
  }

  return logoContent;
}
